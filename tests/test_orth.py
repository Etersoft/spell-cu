import pytest

from spell_cu import orth


@pytest.mark.parametrize('text, form', [
    ('Глаго́летсѧ', 'глаго́летсѧ'),
    ('ОУ҆́БѠ', 'ᲂу҆́бѡ'),
    ('оу҆́бѡ', 'ᲂу҆́бѡ'),
    ('сїи\u0306', 'сїй'),          # NFD input
    ('рᲂдъ', 'родъ'),              # narrow o of old prints
])
def test_fold(text, form):
    assert orth.fold(text) == form


def test_strip():
    assert orth.unstress('ᲂу҆чи́тель') == 'ᲂу҆читель'
    assert orth.unaccent('ᲂу҆чи́тель') == 'ᲂучитель'
    assert orth.unaccent('мі́ръ') == 'мїръ'      # the dots come back
    assert orth.unaccent('в҃і') == 'в҃і'         # but numerals have none
    assert orth.unaccent('тво́й') == 'твой'
    assert orth.unaccent('бжⷭ҇твеннагѡ') == 'бжⷭ҇твеннагѡ'


@pytest.mark.parametrize('word, yes', [
    ('а҃', True), ('рк҃є', True), ('в҃і', True), ('҂ац҃ѕ', True), ('сн҃ъ', False), ('бг҃а', False), ('ст҃ъ', False)])
def test_numeral(word, yes):
    assert orth.is_numeral(word) is yes


@pytest.mark.parametrize('word', [
    'глаго́летсѧ', 'и҆̀хъ', 'ᲂу҆̀бо', 'є҆гда̀', 'гдⷭ҇ь', 'сн҃ъ', 'всей', 'благᲂутро́бїе', 'ѿ', 'в̾', 'ѽ', 'пра́ѻ҆тцєвъ', 'а҆'])
def test_correct_words_have_no_problems(word):
    assert orth.problems(word) == []


@pytest.mark.parametrize('word, problem', [
    ('глаголетсѧ', 'nostress'), ('го̀споди', 'grave'), ('исповѣ́дꙋю', 'nobreathing'), ('вѣ́рую', 'uk'),
    ('еди́ный', 'initial'), ('дꙋ́шꙋ́', 'stresses'), ('нра́в', 'ending'), ('д҃ї', 'numeral'), ('тре́тій', 'dots'), ('cло́во', 'chars'), ('г', 'letter')])
def test_problems(word, problem):
    assert problem in orth.problems(word)


def test_words():
    assert orth.words('Въ з҃і_й де́нь, 12 сло́въ.') == ['въ', 'з҃і', 'де́нь', 'сло́въ']
