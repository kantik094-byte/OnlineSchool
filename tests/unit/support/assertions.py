

def positions(repo, ids) -> list[tuple[str, int]]:
    """Заголовки и позиции элементов, отсортированные по позиции."""
    items = [repo.items[item_id] for item_id in ids]
    return [(item.title, item.position) for item in sorted(items, key=lambda item: item.position)]


def section_positions(uow, section) -> list[tuple[str, int]]:
    """Лекции и вопросы секции в одном ряду: (заголовок лекции или текст вопроса, позиция), по позиции."""
    items = [uow.lectures.items[i] for i in section.lecture_ids] + [uow.questions.items[i] for i in section.question_ids]
    return [(getattr(item, "title", None) or item.text, item.position) for item in sorted(items, key=lambda item: item.position)]


def option_positions(uow, question) -> list[tuple[str, int]]:
    """Тексты и позиции вариантов ответа вопроса, по позиции."""
    items = [uow.answer_options.items[i] for i in question.answer_option_ids]
    return [(item.text, item.position) for item in sorted(items, key=lambda item: item.position)]
