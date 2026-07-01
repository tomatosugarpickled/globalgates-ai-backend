import re

from kiwipiepy import Kiwi


# 노트북에서 학습할 때 사용한 전처리 규칙을 FastAPI에서도 그대로 맞춘다.
# 학습 때와 추론 때의 전처리가 달라지면 모델 성능이 흔들릴 수 있다.
kiwi = Kiwi()
JOSA_TAGS = [
    "JKS",
    "JKC",
    "JKO",
    "JKG",
    "JKB",
    "JKV",
    "JKQ",
    "JX",
    "JC",
    "EC",
    "EF",
    "EP",
    "ETN",
    "ETM",
]


def remove_josa(sentence: str) -> str:
    result = []
    for token in kiwi.tokenize(sentence):
        if token.tag in JOSA_TAGS:
            continue
        result.append(token.lemma)
    return " ".join(result)


def clean_text(input_string: str) -> str:
    return re.sub(r"[-=+,#/\?:^.@*\"※~ㆍ!』‘|\(\)\[\]`'…》”“’·]", " ", input_string)


def preprocess_message(raw_message: str) -> str:
    return clean_text(remove_josa(raw_message))
