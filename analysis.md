# Домашнее задание 6. Статический анализ и CI

После исправлений все шесть проверок завершились с кодом 0. Прошел 71 тест, в том числе два с Java-сервером. Максимальная когнитивная сложность равна 7. Bandit проверил весь каталог `src` без фильтров и не нашел проблем.

| Проверка | Исходный проект | После исправления отступа | Итог |
|---|---|---|---|
| Black | 12 файлов требуют форматирования, 1 не разбирается | — | 17 файлов без изменений |
| Flake8 | 56 замечаний | 84 замечания | 0 |
| CCR001 | 4 метода выше порога | 4 | 0 |
| Pyrefly | 39 ошибок и 1 предупреждение | 18 ошибок и 1 предупреждение | 0 |
| Vulture в `src` | 38 замечаний и ошибка разбора | 34 замечания | 0 с белым списком |
| Bandit в `src` | 12 замечаний, 1 файл пропущен | 16 замечаний | 0, проверены все файлы |
| pytest | 4 ошибки сбора | 58 падений из-за `random`, 11 успешных тестов и 2 ошибки запуска сервера | 71 из 71 |

Второй замер нужен из-за ошибки отступа. В исходнике `call_register` оказался вне класса `AccountManager`. На строке 117 интерпретатор встретил недопустимый отступ перед `call_login`. Четыре модуля тестов не импортировались. Bandit пропустил файл, а Pyrefly сообщил об отсутствующих методах и путях без возврата значения. Когда `call_register` вернулся в класс, стали видны дополнительные нарушения. Эти два набора замечаний нельзя складывать. При промежуточном запуске среда также ограничивала доступ к сокетам.

## 1. Форматирование и стиль

Black привел к общему виду отступы, кавычки, переносы, разделение функций и окончание файлов. В интерфейсах и `OperationException` этого было достаточно. Фрагмент исходного вывода и результат повторного запуска приведены ниже. Абсолютные пути сокращены.

```text
До
error: cannot format src/ru/hse/client/AccountManager.py: cannot use --safe with this file; failed to parse source file AST: unindent does not match any outer indentation level (<unknown>, line 117)
12 files would be reformatted, 4 files would be left unchanged, 1 file would fail to reformat.

После
$ black --check --diff src tests vulture_whitelist.py
All done! ✨ 🍰 ✨
17 files would be left unchanged.
Код возврата 0
```

Единственный параметр в `.flake8` задает длину строки 88 символов, как у Black. Правило E501 работает и после изменения. Проверка стиля отделена от проверки сложности флагом `--extend-ignore=CCR001`. Следующая команда проверяет только CCR001 с порогом 7.

| Правило | Причина и исправление |
|---|---|
| E999 | Восстановлен отступ метода регистрации. |
| E501 | Длинные выражения и вызовы разбиты на строки. Повторяющиеся операции вынесены в отдельные методы. |
| E203, E225 | Вместо срезов с вычисляемой границей при разборе ответа используется `partition`. Проверки кодов через `in` заменили длинные цепочки альтернатив с пропущенным пробелом. |
| E303, E305, W292, W293 | Исправлены пустые строки, пробелы на них и завершающие переводы строк. |
| F401, F811 | Удалены `string`, `Optional`, `Union`, лишний импорт модуля `javaobj`, `JavaInt`, `atexit`, `threading`, `collections`, `Dict`, `closing`, `urlencode` и второй импорт `Lock`. |
| F821 | Удалена генерация неиспользуемого ключа с неизвестным `random`. Ветка с неизвестным `timeout` заменена настоящим ограничением времени HTTP-запроса. |

```text
До
src/ru/hse/client/AccountManager.py:117:75: E999 IndentationError: unindent does not match any outer indentation level
src/ru/hse/Account.py:1:1: F401 'string' imported but unused
src/ru/hse/Account.py:15:13: F821 undefined name 'random'
src/ru/hse/Account.py:31:80: E501 line too long (81 > 79 characters)
src/ru/hse/Account.py:91:37: W292 no newline at end of file
src/ru/hse/OperationResponse.py:69:82: E203 whitespace before ':'
src/ru/hse/OperationResponse.py:130:1: E305 expected 2 blank lines after class or function definition, found 1
src/ru/hse/client/AccountManager.py:14:1: F811 redefinition of unused 'Lock' from line 3
src/ru/hse/client/AccountManager.py:88:59: E225 missing whitespace around operator
src/ru/hse/client/ApiClient.py:41:5: E303 too many blank lines (2)
src/ru/hse/client/ApiClient.py:95:1: W293 blank line contains whitespace

После
$ flake8 src --extend-ignore=CCR001
Код возврата 0
```

## 2. Когнитивная сложность

| Метод | До | После | Что изменилось |
|---|---:|---:|---|
| `Account.withdraw` | 11 | 3 | Особый код `NO_MONEY` допускает возврат баланса только при снятии. |
| `Account.deposit` | 8 | 2 | После проверки хранилища и сессии метод передает ответ общей функции. |
| `Account.get_balance` | 9 | 3 | Отдельно обрабатывает неверную сессию. |
| `OperationResponse.from_string` | 8 | 5 | Разделяет код и тело по первой вертикальной черте. |

Общий метод `_balance_response` имеет сложность 6. Он различает ошибки связи, отсутствие входа и неопределенную ошибку, а для баланса проверяет тип `float`. Неожиданный ответ сохраняется внутри `INCORRECT_RESPONSE`. Метод `_parse_body` со сложностью 3 разбирает текст, число и вложенный ответ. Вертикальная черта внутри текстового тела сохраняется. Значения после исправления измерены отдельным диагностическим запуском CCR001 с порогом 0. В CI порог равен 7.

```text
До
src/ru/hse/Account.py:25:5: CCR001 Cognitive complexity is too high (11 > 7)
src/ru/hse/Account.py:49:5: CCR001 Cognitive complexity is too high (8 > 7)
src/ru/hse/Account.py:69:5: CCR001 Cognitive complexity is too high (9 > 7)
src/ru/hse/OperationResponse.py:56:5: CCR001 Cognitive complexity is too high (8 > 7)

После
$ flake8 src --max-cognitive-complexity=7 --select=CCR001
Код возврата 0
```

## 3. Типы и поведение клиента

Файл `pyrefly.toml` сохранен без изменений. Установка `types-requests` устранила предупреждение `untyped-import`. Остальные исправления относятся к коду.

| Место | Что обнаружил Pyrefly и как устранена причина |
|---|---|
| `Account.__init__` | В список из 256 значений `None` записывались строки. Поле `_private_key` нигде не читалось. Удаление всего вычисления устранило и ошибку типа, и обращение к неизвестному имени. Для хранилища и активной сессии явно указана возможность отсутствия значения. |
| `OperationResponse` | В `__str__` строка ошибочно вызывалась как функция. Теперь она возвращается. Удален неиспользуемый `helper_function` без параметра экземпляра. Готовые ответы объявлены как атрибуты класса. |
| Регистрация и вход | `get_encoded_password` может вернуть `None`. Общий метод `_authenticate` отсеивает пустой логин и пустой результат кодирования до обращения к серверу. Проверка локальной сессии и запись в кеш выполняются под одной блокировкой. Повторная регистрация и повторный вход сохраняют разные коды ошибок. |
| Исключения | Конструктор `OperationException` принимает один объект ответа. В двух местах ему передавались два аргумента, а при выходе использовались неизвестные параметры `code` и `body` и отсутствовал `resp`. Теперь неожиданные коды оборачиваются в `OperationResponse` один раз, а в очередь попадает исключение с этим ответом. |
| Выход | Локальная переменная с номером сессии проверяется на `None` до передачи в `logout`. При успешном ответе запись удаляется под той же блокировкой, что используется при входе. |
| `ApiClient` | Имя аргумента `deposit` приведено к `balance` из интерфейса. В JSON сервер по-прежнему получает поле `amount`. Удален вызов `sleep` со строкой вместо числа. |
| `Client` | Три среза истории исключений недопустимы для абстрактного `Collection`. Метод `get_exceptions` возвращает копию списка, поэтому аннотация уточнена до `list[OperationException]`. |

```text
До
 INFO 39 errors (1 warning)
После исправления отступа
ERROR Could not find name `random` [unknown-name]
ERROR Cannot set item in `list[None]` [unsupported-operation]
ERROR Expected a callable, got `str` [not-callable]
ERROR Instance method `helper_function` must accept the instance as its first positional parameter [bad-function-definition]
ERROR Argument `str | None` is not assignable to parameter `password` with type `str` in function `AccountManager.call_register` [bad-argument-type]
ERROR Expected 1 positional argument, got 2 in function `ru.hse.OperationException.OperationException.__init__` [bad-argument-count]
ERROR Argument `str | None` is not assignable to parameter `password` with type `str` in function `AccountManager.call_login` [bad-argument-type]
ERROR Expected 1 positional argument, got 2 in function `ru.hse.OperationException.OperationException.__init__` [bad-argument-count]
ERROR Argument `Unknown | None` is not assignable to parameter `active_session` with type `int` in function `ru.hse.IAuthorizationSource.IAuthorizationSource.logout` [bad-argument-type]
ERROR Missing argument `resp` in function `ru.hse.OperationException.OperationException.__init__` [missing-argument]
ERROR Unexpected keyword argument `code` in function `ru.hse.OperationException.OperationException.__init__` [unexpected-keyword]
ERROR Unexpected keyword argument `body` in function `ru.hse.OperationException.OperationException.__init__` [unexpected-keyword]
 WARN Cannot find type stubs for module `requests` [untyped-import]
ERROR Could not find name `timeout` [unknown-name]
ERROR Argument `Literal['5']` is not assignable to parameter `seconds` with type `SupportsIndex | float` in function `time.sleep` [bad-argument-type]
ERROR Class member `ApiClient.deposit` overrides parent class `IAccountDataSource` in an inconsistent manner [bad-override-param-name]
ERROR Cannot index into `Collection[OperationException]` [bad-index]
ERROR Cannot index into `Collection[OperationException]` [bad-index]
ERROR Cannot index into `Collection[OperationException]` [bad-index]
 INFO 18 errors (1 warning)

После
$ pyrefly check
 INFO Checking project configured at `pyrefly.toml`
 INFO 0 errors
Код возврата 0
```

## 4. Мертвый код и белый список

Из `deposit` удален недостижимый возврат 42. Из `OperationResponse` удалены ветка с заведомо ложным условием, вспомогательная функция с возвратом 42 и печать после возврата. Удалены восемь неиспользуемых экземпляров ответов и их первоначальные объявления. Сами числовые коды сохранены. Из трех оставшихся готовых ответов каждый используется в операциях со счетом.

Удалены невостребованный тестовый метод `get_account_manager` и дублирующий `ping_server`. Метод интерфейса `ping` сохранен и использует `retry_count`. Замечания о неиспользуемых `Account`, геттерах и подключении хранилища исчезли после восстановления структуры `AccountManager`.

В `vulture_whitelist.py` перечислены только внешние обращения, которые анализатор не видит при раздельной проверке каталогов.

- `Client` создается в тестах и служит точкой входа в библиотеку.
- `JavaClass.name`, `serialVersionUID`, `flags`, `superclass`, `fields_names`, `fields_types` и `JavaObject.classdesc` читает сериализатор зависимости `javaobj-py3`. Проверена запись и обратное чтение целых и дробных чисел, строк и вложенного ответа.
- `Mock.return_value` задает результат вызова, `Mock.side_effect` задает последовательность ответов. Их читает `unittest.mock`.

```text
До
src/ru/hse/client/AccountManager.py:117: unindent does not match any outer indentation level at "def call_login(self, login: str, password: str) -> OperationResponse:"
src/ru/hse/Account.py:60: unreachable code after 'return' (100% confidence)
src/ru/hse/client/ApiClient.py:93: unused method 'ping_server' (60% confidence)
src/ru/hse/client/Client.py:16: unused method 'get_account_manager' (60% confidence)
src/ru/hse/OperationResponse.py:70: unsatisfiable 'if' condition (100% confidence)
src/ru/hse/OperationResponse.py:114: unused function 'helper_function' (60% confidence)
src/ru/hse/OperationResponse.py:117: unreachable code after 'return' (100% confidence)

После
$ vulture src vulture_whitelist.py
Код возврата 0
```

## 5. Bandit в исходниках

| Код | Число | Исправление |
|---|---:|---|
| B311 | 1 | Удален неиспользуемый псевдослучайный ключ, зависевший от логина. |
| B403 | 1 | Раньше запись использовала Python pickle, а чтение ожидало объект Java. Для чисел теперь используется единый формат Java Long и Double в Base64. Дескрипторы задают тип поля, идентификатор версии и базовый класс Number. Текст и вложенные ответы сохраняют свои режимы. |
| B107 | 1 | Пустая строка по умолчанию заменена на `None`. При отсутствии пароля запрос не отправляется. Префикс `encoded_` оставлен для совместимости с учебным протоколом. Он не обеспечивает криптографическую защиту. |
| B101 | 3 | Источники данных проверяются при инициализации и сохраняются только после проверки. Теперь результат проверки не зависит от того, удаляет ли Python выражения `assert` при оптимизации. |
| B404, B602 | 1 и 2 | Удалены импорт `subprocess` и оба запуска команды через оболочку. Библиотека `icmplib` выполняет ICMP-запросы без подстановки имени узла в командную строку. |
| B113 | 6 | Для снятия, пополнения, баланса, регистрации, входа и выхода используется общий `_post` с тайм-аутом 10 секунд. Параметр `json` задает формат запроса. Для сетевых исключений сохранено преобразование в коды клиента. |
| B501 | 1 | При пополнении удалено отключение проверки TLS-сертификата. Для HTTPS действует стандартная проверка Requests. |

```text
До
Files skipped (1):
	src/ru/hse/client/AccountManager.py (syntax error while parsing AST from file)
После исправления отступа
>> Issue: [B101:assert_used] Use of assert detected. The enclosed code will be removed when compiling to optimised byte code.
>> Issue: [B107:hardcoded_password_default] Possible hardcoded password: ''
>> Issue: [B113:request_without_timeout] Call to requests without timeout
>> Issue: [B311:blacklist] Standard pseudo-random generators are not suitable for security/cryptographic purposes.
>> Issue: [B403:blacklist] Consider possible security implications associated with pickle module.
>> Issue: [B404:blacklist] Consider possible security implications associated with the subprocess module.
>> Issue: [B501:request_with_no_cert_validation] Call to requests with verify=False disabling SSL certificate checks, security issue.
>> Issue: [B602:subprocess_popen_with_shell_equals_true] subprocess call with shell=True identified, security issue.
После всех исправлений
$ bandit -r src
	No issues identified.
Files skipped (0):
Код возврата 0
```

## 6. Дополнительная проверка тестов

Сохранены все 52 тестовых метода и параметризация. При запуске pytest получается 71 случай.

### Vulture

Первый запуск дал 117 замечаний. Удалены 28 присваиваний `encoded_password`, три `encodedIncorrect` и одно `manager`. Моки возвращали заранее заданный ответ, и подготовленные значения нигде не читались. Запись в `activeSession` исправлена на реальное поле `active_session`. Убраны лишние локальные значения баланса, неиспользуемые импорты и имена исключений. В восьми блоках `pytest.raises` вызов входил в выражение с неиспользуемым кортежем и строкой. Оставлены сам вызов и проверка исключения.

Фикстура `server_for_tests` вызывалась автоматически. Теперь ее результат явно получает фикстура `client`, которую запрашивают системные тесты. Остались 78 присваиваний `return_value` и 5 присваиваний `side_effect`. Удаление этих настроек изменило бы ответы моков.

```text
До
tests/ru/hse/client/TestServerClientSystem.py:24: unused method 'server_for_tests' (60% confidence)
tests/ru/hse/client/TestServerlessAccountManagerAuth.py:21: unused variable 'encoded_password' (60% confidence)
tests/ru/hse/client/TestServerlessAccountManagerAuth.py:26: unused attribute 'return_value' (60% confidence)
tests/ru/hse/client/TestServerlessAccountManagerAuth.py:43: unused variable 'encodedIncorrect' (60% confidence)
tests/ru/hse/client/TestServerlessAccountManagerAuth.py:105: unused attribute 'side_effect' (60% confidence)
tests/ru/hse/client/TestServerlessClientIntegrationAuth.py:148: unused attribute 'activeSession' (60% confidence)

После
$ vulture tests vulture_whitelist.py
Код возврата 0
```

### Bandit

Без исключений `bandit -r tests` выдал 182 замечания до исправлений и 179 после. Все сообщения имели уровень Low.

| Правило | До | После | Решение |
|---|---:|---:|---|
| B101 | 142 | 145 | pytest использует `assert` для проверок. В системных тестах добавлены три проверки успешного выхода. В CI это правило исключено только для тестов. |
| B105 | 33 | 32 | `somePassword` и `wrongPassword` представляют входные данные сценариев с моками. Одна лишняя переменная удалена. Исключение действует только для файлов `TestServerless*.py`. |
| B110 | 2 | 0 | Пустые обработчики исключений при остановке заменены на `finally`, ожидание завершения и принудительную остановку по тайм-ауту. |
| B311 | 2 | 0 | Случайные номера от 0 до 2000 могли повторяться. Для уникальных логинов используется `token_hex(6)`. |
| B607 | 1 | 0 | Путь к Java определяется через `which` и приводится к абсолютному пути. При отсутствии Java тест завершается с ошибкой. |
| B404, B603 | 1 и 1 | 1 и 1 | Системная фикстура запускает поставленный JAR. Аргументы передаются списком без оболочки, порт выбирает ОС. Только в файле этой фикстуры разрешены импорт `subprocess` и вызов `Popen`. |

Эти исключения не распространяются на `src`. Внутри указанных тестовых файлов Bandit также пропустит новые совпадения по этим правилам. Поэтому при изменении тестовых данных и параметров запуска полезен повторный полный анализ без исключений.

```text
До
>> Issue: [B101:assert_used] Use of assert detected. The enclosed code will be removed when compiling to optimised byte code.
>> Issue: [B105:hardcoded_password_string] Possible hardcoded password: 'somePassword'
>> Issue: [B110:try_except_pass] Try, Except, Pass detected.
>> Issue: [B311:blacklist] Standard pseudo-random generators are not suitable for security/cryptographic purposes.
>> Issue: [B404:blacklist] Consider possible security implications associated with the subprocess module.
>> Issue: [B603:subprocess_without_shell_equals_true] subprocess call - check for execution of untrusted input.
>> Issue: [B607:start_process_with_partial_path] Starting a process with a partial executable path
После без исключений
>> Issue: [B101:assert_used] Use of assert detected. The enclosed code will be removed when compiling to optimised byte code.
>> Issue: [B105:hardcoded_password_string] Possible hardcoded password: 'somePassword'
>> Issue: [B404:blacklist] Consider possible security implications associated with the subprocess module.
>> Issue: [B603:subprocess_without_shell_equals_true] subprocess call - check for execution of untrusted input.
После с настройками CI
$ bandit -s B101,B105 tests/ru/hse/client/TestServerlessAccountManagerAuth.py tests/ru/hse/client/TestServerlessAccountModuleData.py tests/ru/hse/client/TestServerlessClientIntegrationAuth.py tests/ru/hse/client/TestServerlessClientIntegrationData.py
	No issues identified.
Код возврата 0
$ bandit -s B101,B404,B603 tests/ru/hse/client/TestServerClientSystem.py
	No issues identified.
Код возврата 0
```

## 7. Системные тесты и порядок CI

При локальной проверке порт 7000 уже занимала служба macOS. Запрос регистрации получал HTTP 403. После перехода на свободный порт обнаружилась еще одна причина нестабильности. Javalin открывал сокет до регистрации маршрутов, и ранний запрос получал HTTP 404. Теперь фикстура передает свободный порт серверу и ждет сообщения о готовности с ограничением в 12 секунд. База и журнал создаются во временной папке. Возможность задать `SERVER_URL` сохранена.

На чистой базе первая регистрация вернула `SUCCEED[0]`. Для этой сессии сервер подтвердил баланс `SUCCEED[0.0]` и выход `SUCCEED`. Повторный вход вернул `SUCCEED[1]`. Поэтому в клиенте отсутствие сессии обозначает `None`, а системные тесты проверяют целочисленный неотрицательный номер и результат выхода. Проверка логического значения ошибочно отвергала 0.

```text
До
E   IndentationError: unindent does not match any outer indentation level
4 errors in 0.17s

После
$ pytest -q
.......................................................................  [100%]
71 passed in 5.92s
Код возврата 0
```

Workflow запускается на `push` и `pull_request`. Используются Python 3.12 и Java 25. В `requirements.txt` добавлена зависимость для ICMP. Версии инструментов и пакета типов закреплены в `requirements-ci.txt`. Исходные `pytest.ini` и `pyrefly.toml` не менялись.

В одном задании последовательно выполняются Black, Flake8, CCR001, Pyrefly, Vulture, Bandit и pytest. Проверки тестов входят в этапы Vulture и Bandit. Для каждой команды в `report.md` записываются оба потока вывода и код возврата. Режим `pipefail` сохраняет ошибку анализатора при передаче вывода через `tee`. Ненулевой код останавливает цепочку. Сформированный отчет выводится в сводке запуска, а при успехе загружается как артефакт `static-analysis-report`.

Локальный прогон выполнен тем же блоком команд, который используется в workflow. В примерах приведены фрагменты вывода. Пустой вывод Flake8 и Vulture при коде 0 означает отсутствие замечаний.
