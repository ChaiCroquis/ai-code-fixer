import pytest
import sample_target  # Import the module to access its functions and global state


# Test for calculate_discounted_price
class TestCalculateDiscountedPrice:
    def test_standard_discount(self):
        assert sample_target.calculate_discounted_price(100, 0.1) == pytest.approx(90.0)
        assert sample_target.calculate_discounted_price(200, 0.25) == pytest.approx(
            150.0
        )
        assert sample_target.calculate_discounted_price(50, 0.5) == pytest.approx(25.0)

    def test_zero_discount(self):
        assert sample_target.calculate_discounted_price(100, 0) == pytest.approx(100.0)
        assert sample_target.calculate_discounted_price(50.5, 0) == pytest.approx(50.5)

    def test_full_discount(self):
        assert sample_target.calculate_discounted_price(100, 1) == pytest.approx(0.0)
        assert sample_target.calculate_discounted_price(75.25, 1) == pytest.approx(0.0)

    def test_floating_point_values(self):
        assert sample_target.calculate_discounted_price(99.99, 0.05) == pytest.approx(
            94.9905
        )
        assert sample_target.calculate_discounted_price(
            100.0, 0.33333333
        ) == pytest.approx(100 * (1 - 0.33333333))
        assert sample_target.calculate_discounted_price(123.45, 0.123) == pytest.approx(
            123.45 * (1 - 0.123)
        )

    def test_price_is_zero(self):
        assert sample_target.calculate_discounted_price(0, 0.1) == pytest.approx(0.0)
        assert sample_target.calculate_discounted_price(0, 0) == pytest.approx(0.0)
        assert sample_target.calculate_discounted_price(0, 1) == pytest.approx(0.0)

    def test_invalid_price_raises_value_error(self):
        with pytest.raises(
            ValueError, match="Invalid input for price or discount_rate"
        ):
            sample_target.calculate_discounted_price(-10, 0.1)
        with pytest.raises(
            ValueError, match="Invalid input for price or discount_rate"
        ):
            sample_target.calculate_discounted_price(-0.01, 0.1)

    def test_invalid_discount_rate_less_than_zero_raises_value_error(self):
        with pytest.raises(
            ValueError, match="Invalid input for price or discount_rate"
        ):
            sample_target.calculate_discounted_price(100, -0.1)
        with pytest.raises(
            ValueError, match="Invalid input for price or discount_rate"
        ):
            sample_target.calculate_discounted_price(50, -0.001)

    def test_invalid_discount_rate_greater_than_one_raises_value_error(self):
        with pytest.raises(
            ValueError, match="Invalid input for price or discount_rate"
        ):
            sample_target.calculate_discounted_price(100, 1.1)
        with pytest.raises(
            ValueError, match="Invalid input for price or discount_rate"
        ):
            sample_target.calculate_discounted_price(200, 1.0001)
        with pytest.raises(
            ValueError, match="Invalid input for price or discount_rate"
        ):
            sample_target.calculate_discounted_price(10, 2)


# Test for format_name
class TestFormatName:
    def test_standard_names(self):
        assert sample_target.format_name("John", "Doe") == "Formatted: John Doe"
        assert sample_target.format_name("Alice", "Smith") == "Formatted: Alice Smith"
        assert sample_target.format_name("Pytest", "User") == "Formatted: Pytest User"

    def test_empty_first_name(self):
        assert sample_target.format_name("", "Doe") == "Formatted:  Doe"

    def test_empty_last_name(self):
        assert sample_target.format_name("John", "") == "Formatted: John "

    def test_empty_names(self):
        assert sample_target.format_name("", "") == "Formatted:  "

    def test_names_with_leading_trailing_spaces(self):
        # The function concatenates as-is, so spaces should be preserved.
        assert (
            sample_target.format_name("  First", "Last  ")
            == "Formatted:   First Last  "
        )
        assert sample_target.format_name("  ", "  ") == "Formatted:    "
        assert sample_target.format_name("Test ", " Name") == "Formatted: Test   Name"

    def test_names_with_special_characters(self):
        assert sample_target.format_name("O'Malley", "Jr.") == "Formatted: O'Malley Jr."
        assert (
            sample_target.format_name("María", "González")
            == "Formatted: María González"
        )


# Test for increment_counter
class TestIncrementCounter:
    # Fixture to reset sample_target.GLOBAL_COUNTER before each test.
    # This ensures tests are independent of the order they run in and previous state.
    @pytest.fixture(autouse=True)
    def reset_global_counter(self):
        # Store the original value of GLOBAL_COUNTER from the module being tested.
        # This is important in case `sample_target.py` was imported by other tests
        # or had its state modified. We want to restore it cleanly.
        original_global_counter_value = sample_target.GLOBAL_COUNTER
        sample_target.GLOBAL_COUNTER = 0  # Set to 0 for a clean test start
        yield  # Run the test
        # Restore the original value after the test finishes.
        sample_target.GLOBAL_COUNTER = original_global_counter_value

    def test_increments_from_zero_to_one(self):
        assert sample_target.increment_counter() == 1

    def test_increments_to_expected_value_after_multiple_calls(self):
        assert sample_target.increment_counter() == 1
        assert sample_target.increment_counter() == 2
        assert sample_target.increment_counter() == 3

    def test_counter_state_is_independent_per_test(self):
        # Due to the `reset_global_counter` fixture, this test starts from 0
        assert sample_target.increment_counter() == 1

    def test_value_is_returned(self):
        # This test ensures the returned value is indeed the incremented counter.
        # It implicitly starts from 0 due to the fixture.
        assert sample_target.increment_counter() == 1
        assert sample_target.increment_counter() == 2
        # After these calls, GLOBAL_COUNTER in sample_target is 2.
        # The fixture will reset it to its original value (0) after this test.
