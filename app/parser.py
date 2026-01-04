import re

STOP_WORDS = {"потратил", "расход", "доход"}

def parse_operations(text: str):
    text = text.lower()

    # убираем служебные слова
    for word in STOP_WORDS:
        text = text.replace(word, "")

    tokens = text.split()
    operations = []

    i = 0
    while i < len(tokens):
        token = tokens[i]

        # если число
        if token.isdigit():
            amount = int(token)
            category = "прочее"

            # если следующее слово есть и не число — это категория
            if i + 1 < len(tokens) and not tokens[i + 1].isdigit():
                category = tokens[i + 1]
                i += 1

            operations.append((amount, category))

        i += 1

    return operations
