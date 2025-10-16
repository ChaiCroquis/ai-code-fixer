def calculate_discounted_price(price: float, discount_rate: float) -> float:
    if price < 0 or discount_rate < 0 or discount_rate > 1:
        raise ValueError("Invalid input for price or discount_rate")

    final_price = price * (1 - discount_rate)

    return final_price


def format_name(first_name: str, last_name: str) -> str:
    full_name = first_name + " " + last_name

    def format_value(value_to_format: str) -> str:
        return f"Formatted: {value_to_format}"

    return format_value(full_name)


GLOBAL_COUNTER = 0


def increment_counter() -> int:
    global GLOBAL_COUNTER
    GLOBAL_COUNTER += 1
    return GLOBAL_COUNTER
