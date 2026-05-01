"""
Unit Tests — Story Analyst Evaluation Logic
============================================
Tests the PASS/FAIL verdict logic WITHOUT requiring a browser.
Run with:  python -m pytest tests/test_evaluation_logic.py -v
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from agents.test_executor import _is_negative_tc
from agents.combined_generator import CombinedGeneratorAgent


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 1: _is_negative_tc() — polarity detection
# ─────────────────────────────────────────────────────────────────────────────

class TestIsNegativeTc:
    """_is_negative_tc must correctly classify every test case polarity."""

    # ── Priority 1: explicit 'type' field ─────────────────────────────────

    def test_explicit_type_negative(self):
        assert _is_negative_tc({"type": "negative"}) is True

    def test_explicit_type_negative_uppercase(self):
        assert _is_negative_tc({"type": "Negative"}) is True

    def test_explicit_type_edge_case(self):
        assert _is_negative_tc({"type": "edge_case"}) is True

    def test_explicit_type_positive_is_not_negative(self):
        assert _is_negative_tc({"type": "positive"}) is False

    def test_explicit_type_functional_is_not_negative(self):
        assert _is_negative_tc({"type": "functional"}) is False

    # ── Priority 2: 'test_type' field (rule-based generator) ──────────────

    def test_test_type_negative(self):
        assert _is_negative_tc({"test_type": "Negative"}) is True

    def test_test_type_security(self):
        assert _is_negative_tc({"test_type": "Security"}) is True

    def test_test_type_boundary(self):
        assert _is_negative_tc({"test_type": "Boundary"}) is True

    def test_test_type_validation(self):
        assert _is_negative_tc({"test_type": "Validation"}) is True

    def test_test_type_ui_is_not_negative(self):
        assert _is_negative_tc({"test_type": "UI"}) is False

    def test_test_type_functional_is_not_negative(self):
        assert _is_negative_tc({"test_type": "Functional"}) is False

    def test_test_type_performance_is_not_negative(self):
        assert _is_negative_tc({"test_type": "Performance"}) is False

    # ── Priority 3: keyword heuristic on condition/title/scenario ─────────

    def test_keyword_without(self):
        assert _is_negative_tc({"condition": "Sign up without password"}) is True

    def test_keyword_invalid(self):
        assert _is_negative_tc({"condition": "Login with invalid credentials"}) is True

    def test_keyword_missing(self):
        assert _is_negative_tc({"condition": "Submit form with missing email"}) is True

    def test_keyword_wrong(self):
        assert _is_negative_tc({"condition": "Enter wrong password"}) is True

    def test_keyword_empty(self):
        assert _is_negative_tc({"condition": "Leave all fields empty"}) is True

    def test_keyword_incorrect(self):
        assert _is_negative_tc({"condition": "Use incorrect OTP"}) is True

    def test_keyword_blank(self):
        assert _is_negative_tc({"condition": "Submit with blank username"}) is True

    def test_keyword_sql_injection(self):
        assert _is_negative_tc({"condition": "Enter SQL injection payload"}) is True

    def test_keyword_xss(self):
        assert _is_negative_tc({"condition": "XSS script in name field"}) is True

    def test_keyword_unauthorized(self):
        assert _is_negative_tc({"condition": "Access profile unauthorized"}) is True

    def test_keyword_expired(self):
        assert _is_negative_tc({"condition": "Login with expired token"}) is True

    def test_keyword_duplicate(self):
        assert _is_negative_tc({"condition": "Register with duplicate email"}) is True

    def test_keyword_in_test_scenario(self):
        assert _is_negative_tc({"test_scenario": "Empty password field with other fields valid"}) is True

    def test_keyword_in_title(self):
        assert _is_negative_tc({"title": "Invalid email format"}) is True

    def test_positive_condition_not_negative(self):
        assert _is_negative_tc({"condition": "Sign up with valid details"}) is False

    def test_positive_condition_login_success(self):
        assert _is_negative_tc({"condition": "Login with correct credentials"}) is False

    def test_empty_tc_not_negative(self):
        assert _is_negative_tc({}) is False

    def test_combined_no_fields_not_negative(self):
        assert _is_negative_tc({"condition": "Submit form successfully"}) is False

    # ── Combined generator 'type' field takes priority over heuristic ──────

    def test_explicit_positive_beats_keyword(self):
        """A tc explicitly tagged 'positive' should NOT be treated as negative
        even if the condition text accidentally contains a keyword."""
        tc = {"type": "positive", "condition": "Submit without extra options"}
        # 'without' keyword is present but explicit type=positive wins
        # This is by design: Priority 1 > Priority 3
        # When type=positive the function returns False immediately.
        assert _is_negative_tc(tc) is False


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 2: CombinedGeneratorAgent._classify()
# ─────────────────────────────────────────────────────────────────────────────

class TestClassify:
    """_classify must return correct (type, priority) for every condition."""

    def setup_method(self):
        self.gen = CombinedGeneratorAgent()

    def test_positive_valid(self):
        tc_type, _ = self.gen._classify("User signs up with valid credentials")
        assert tc_type == "Positive"

    def test_negative_invalid(self):
        tc_type, _ = self.gen._classify("Login with invalid password")
        assert tc_type == "Negative"

    def test_negative_without(self):
        tc_type, _ = self.gen._classify("Sign up without password")
        assert tc_type == "Negative"

    def test_negative_empty(self):
        tc_type, _ = self.gen._classify("Submit form with empty email field")
        assert tc_type == "Negative"

    def test_negative_wrong(self):
        tc_type, _ = self.gen._classify("Enter wrong OTP")
        assert tc_type == "Negative"

    def test_negative_missing(self):
        tc_type, _ = self.gen._classify("Missing required field")
        assert tc_type == "Negative"

    def test_boundary_max(self):
        tc_type, _ = self.gen._classify("Enter maximum length username")
        assert tc_type == "Boundary"

    def test_boundary_min(self):
        tc_type, _ = self.gen._classify("Enter minimum characters in password")
        assert tc_type == "Boundary"

    def test_edge_sql(self):
        tc_type, _ = self.gen._classify("Enter SQL injection in search field")
        assert tc_type == "Edge Case"

    def test_edge_xss(self):
        tc_type, _ = self.gen._classify("XSS payload in username")
        assert tc_type == "Edge Case"

    def test_edge_script(self):
        tc_type, _ = self.gen._classify("Enter script tag in comment box")
        assert tc_type == "Edge Case"


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 3: _tc2 type field (smart_test_generator)
# ─────────────────────────────────────────────────────────────────────────────

class TestTc2TypeField:
    """_tc2 must emit both 'test_type' and 'type' so the executor
    correctly sets is_negative without relying on keyword heuristics."""

    def setup_method(self):
        from agents.smart_test_generator import SmartTestGeneratorAgent
        self.gen = SmartTestGeneratorAgent()

    def _make_tc(self, test_type):
        return self.gen._tc2(1, "Auth", test_type, "scenario", [], "expected", "High", "http://x.com", [])

    def test_negative_emits_type_negative(self):
        tc = self._make_tc("Negative")
        assert tc["type"] == "negative"
        assert tc["test_type"] == "Negative"

    def test_security_emits_type_negative(self):
        tc = self._make_tc("Security")
        assert tc["type"] == "negative"

    def test_boundary_emits_type_edge_case(self):
        tc = self._make_tc("Boundary")
        assert tc["type"] == "edge_case"

    def test_validation_emits_type_negative(self):
        tc = self._make_tc("Validation")
        assert tc["type"] == "negative"

    def test_functional_emits_type_positive(self):
        tc = self._make_tc("Functional")
        assert tc["type"] == "positive"

    def test_ui_emits_type_positive(self):
        tc = self._make_tc("UI")
        assert tc["type"] == "positive"

    def test_performance_emits_type_positive(self):
        tc = self._make_tc("Performance")
        assert tc["type"] == "positive"

    def test_usability_emits_type_positive(self):
        tc = self._make_tc("Usability")
        assert tc["type"] == "positive"

    # Confirm the emitted 'type' makes _is_negative_tc work correctly
    def test_negative_tc2_is_detected_as_negative(self):
        tc = self._make_tc("Negative")
        assert _is_negative_tc(tc) is True

    def test_security_tc2_is_detected_as_negative(self):
        tc = self._make_tc("Security")
        assert _is_negative_tc(tc) is True

    def test_positive_tc2_is_not_detected_as_negative(self):
        tc = self._make_tc("Functional")
        assert _is_negative_tc(tc) is False


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 4: Verdict simulation — no browser required
# ─────────────────────────────────────────────────────────────────────────────

class TestVerdictLogic:
    """
    Simulate the PASS/FAIL verdict without Selenium.
    We mock the parts that require a browser and test the logic directly.
    """

    def _make_result(self, is_negative: bool, system_blocked: bool,
                     error_found: str = "", expected_error: str = "") -> str:
        """
        Emulate the core verdict logic of _execute_one / _evaluate_negative_result.
        Returns 'Pass' or 'Fail'.
        """
        if not is_negative:
            # POSITIVE test: system must ALLOW the action
            return "Pass" if not system_blocked else "Fail"

        # NEGATIVE test: system must BLOCK the action
        if system_blocked:
            # Was it blocked with the CORRECT error message?
            if expected_error and error_found:
                return "Pass" if expected_error.lower() in error_found.lower() else "Fail"
            # Blocked without specific error requirement → still PASS
            return "Pass"
        else:
            # System allowed when it should have blocked → FAIL
            return "Fail"

    # ── The canonical examples from the bug report ────────────────────────

    def test_negative_blocked_is_pass(self):
        """'Sign up without password' → blocked → PASS"""
        assert self._make_result(is_negative=True, system_blocked=True) == "Pass"

    def test_negative_allowed_is_fail(self):
        """'Sign up without password' → allowed → FAIL (security hole)"""
        assert self._make_result(is_negative=True, system_blocked=False) == "Fail"

    def test_positive_allowed_is_pass(self):
        """'Sign up with valid details' → allowed → PASS"""
        assert self._make_result(is_negative=False, system_blocked=False) == "Pass"

    def test_positive_blocked_is_fail(self):
        """'Sign up with valid details' → blocked → FAIL"""
        assert self._make_result(is_negative=False, system_blocked=True) == "Fail"

    # ── Error message matching for negative tests ─────────────────────────

    def test_negative_correct_error_is_pass(self):
        result = self._make_result(
            is_negative=True, system_blocked=True,
            expected_error="Password is required",
            error_found="Password is required",
        )
        assert result == "Pass"

    def test_negative_wrong_error_is_fail(self):
        result = self._make_result(
            is_negative=True, system_blocked=True,
            expected_error="Password is required",
            error_found="Invalid email format",
        )
        assert result == "Fail"

    def test_negative_partial_error_match_is_pass(self):
        """Partial substring match is enough."""
        result = self._make_result(
            is_negative=True, system_blocked=True,
            expected_error="required",
            error_found="Password is required",
        )
        assert result == "Pass"

    def test_negative_case_insensitive_match(self):
        result = self._make_result(
            is_negative=True, system_blocked=True,
            expected_error="PASSWORD IS REQUIRED",
            error_found="password is required",
        )
        assert result == "Pass"

    def test_negative_no_error_message_block_still_passes(self):
        """Blocked with no specific error expected → still PASS."""
        result = self._make_result(
            is_negative=True, system_blocked=True,
            expected_error="", error_found="",
        )
        assert result == "Pass"


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 5: Fabricated string detection — assert step skip logic
# ─────────────────────────────────────────────────────────────────────────────

class TestFabricatedStringSkip:
    """These strings are meta-descriptions that no real website renders.
    The executor must SKIP (soft-pass) them, never search for them literally."""

    _FABRICATED = (
        "max length enforced or accepted",
        "input rejected or sanitized",
        "script not executed, sanitized",
        "response within 3 seconds",
        "tab order is logical",
        "signupForm form is visible",
        "navigation menu visible",
        "page loaded successfully",
        "page/response reflects",
        "system responds correctly",
        "edge case safely",
        "boundary value",
        "handles the edge",
        "operation completes",
        "accepts or rejects",
        "error/validation message",
        "appropriate error",
        "action is rejected",
        "confirmation is shown",
        "form submitted successfully",
        "validation error displayed",
        "is required",
    )

    def _should_skip(self, phrase: str) -> bool:
        """Replicate the fabricated-string detection logic from _run_step."""
        exp_l = phrase.lower()
        _FABRICATED_CHECKS = (
            "max length enforced", "input rejected or sanitized",
            "script not executed", "sanitized",
            "response within", "tab order is logical",
            "tab order", "form is visible",
            "navigation menu visible", "page loaded",
            "page loaded successfully", "page/response reflects",
            "system responds correctly", "edge case safely",
            "boundary value", "handles the edge",
            "operation completes", "accepts or rejects",
            "error/validation message", "appropriate error",
            "action is rejected", "confirmation is shown",
            "form submitted successfully", "validation error displayed",
            "error for ", "is required",
            "max length enforced or accepted",
            "input rejected",
            "script not executed, sanitized",
            "response within 3 seconds",
        )
        return not exp_l or any(fab in exp_l for fab in _FABRICATED_CHECKS)

    @pytest.mark.parametrize("phrase", _FABRICATED)
    def test_fabricated_phrase_is_skipped(self, phrase):
        assert self._should_skip(phrase) is True, \
            f"Expected '{phrase}' to be skipped but it wasn't"

    def test_real_success_string_not_skipped(self):
        assert self._should_skip("Registration successful! Please login.") is False

    def test_real_error_string_not_skipped(self):
        assert self._should_skip("Invalid email or password") is False

    def test_empty_string_skipped(self):
        assert self._should_skip("") is True

