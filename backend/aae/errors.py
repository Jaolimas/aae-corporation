"""Frases em português para os erros de validação mais comuns do Pydantic."""
TEXT = {
    "missing": "campo obrigatório", "extra_forbidden": "campo não previsto", "json_invalid": "o arquivo não é um JSON válido",
    "string_type": "use texto", "string_too_short": "use ao menos {min_length} caracteres", "string_too_long": "use no máximo {max_length} caracteres",
    "string_pattern_mismatch": "formato inválido", "int_type": "use um número inteiro", "int_parsing": "use um número inteiro", "int_from_float": "use um número inteiro",
    "float_type": "use um número", "float_parsing": "use um número", "finite_number": "use um número", "bool_type": "use verdadeiro ou falso", "bool_parsing": "use verdadeiro ou falso",
    "greater_than": "use um valor maior que {gt}", "greater_than_equal": "use {ge} ou mais", "less_than": "use um valor menor que {lt}", "less_than_equal": "use {le} ou menos",
    "literal_error": "opção inválida", "enum": "opção inválida", "uuid_parsing": "identificador inválido", "date_from_datetime_parsing": "data inválida", "date_parsing": "data inválida",
    "list_type": "use uma lista", "dict_type": "use um objeto", "model_type": "use um objeto", "model_attributes_type": "use um objeto", "too_short": "faltam itens", "too_long": "há itens demais",
}


def said(e: dict) -> str:
    """Mensagem de um item de `errors()`. Tipo sem tradução mantém o texto original."""
    t = TEXT.get(e["type"])
    num = {k: f"{v:g}".replace(".", ",") if isinstance(v, float) else v for k, v in e.get("ctx", {}).items()}
    return t.format(**num) if t else e["msg"].removeprefix("Value error, ")
