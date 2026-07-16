"""capability schema 與控制指令驗證的單元測試。"""
import pytest

from app.schemas.capabilities import (
    Capability,
    CommandValidationError,
    _validate_value,
    validate_command,
)


class TestValidateCommand:
    def test_accepts_valid_fan_command(self):
        result = validate_command("fan", {"power": True, "speed": 2})

        assert result == {"power": True, "speed": 2}

    def test_accepts_valid_light_command(self):
        result = validate_command("light", {"brightness": 80})

        assert result == {"brightness": 80}

    def test_rejects_unknown_device_type(self):
        with pytest.raises(CommandValidationError, match="未知的設備類型"):
            validate_command("toaster", {"power": True})

    def test_rejects_empty_params(self):
        with pytest.raises(CommandValidationError, match="不可為空"):
            validate_command("fan", {})

    def test_rejects_unsupported_param(self):
        with pytest.raises(CommandValidationError, match="不支援參數"):
            validate_command("fan", {"brightness": 50})

    def test_rejects_int_for_bool_param(self):
        with pytest.raises(CommandValidationError, match="必須是布林值"):
            validate_command("fan", {"power": 1})

    def test_rejects_bool_for_int_param(self):
        with pytest.raises(CommandValidationError, match="必須是整數"):
            validate_command("fan", {"speed": True})

    def test_rejects_value_below_min(self):
        with pytest.raises(CommandValidationError, match="不可小於"):
            validate_command("fan", {"speed": 0})

    def test_rejects_value_above_max(self):
        with pytest.raises(CommandValidationError, match="不可大於"):
            validate_command("light", {"brightness": 101})

    def test_does_not_mutate_input(self):
        params = {"power": True}

        result = validate_command("fan", params)

        assert result is not params


class TestEnumCapability:
    def test_accepts_listed_option(self):
        cap = Capability(type="enum", label="模式", options=["auto", "sleep"])

        assert _validate_value("mode", cap, "auto") == "auto"

    def test_rejects_unlisted_option(self):
        cap = Capability(type="enum", label="模式", options=["auto", "sleep"])

        with pytest.raises(CommandValidationError, match="其中之一"):
            _validate_value("mode", cap, "turbo")
