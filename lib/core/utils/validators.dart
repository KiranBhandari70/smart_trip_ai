// This file provides reusable form validation methods for email, password, and required text fields.
// Returning an error message string shows red helper text under TextFormFields, while null means valid.

// Utility class containing static validator functions used across Login, Register, and Profile forms.
class Validators {
  // Checks that the email field is not empty and follows a standard email address pattern.
  static String? validateEmail(String? value) {
    if (value == null || value.isEmpty) {
      return 'Email is required';
    }
    // Regular expression to verify username, @ symbol, domain name, and extension.
    final emailRegex = RegExp(r'^[\w-\.]+@([\w-]+\.)+[\w-]{2,4}$');
    if (!emailRegex.hasMatch(value)) {
      return 'Please enter a valid email address';
    }
    return null;
  }

  // Enforces strong password rules: minimum length, uppercase letter, digit, and special symbol.
  static String? validatePassword(String? value) {
    if (value == null || value.trim().isEmpty) {
      return 'Password is required';
    }

    // Require at least 8 characters for basic password strength.
    if (value.length < 8) {
      return 'Password must be at least 8 characters';
    }

    // Require at least one capital letter from A to Z.
    if (!RegExp(r'[A-Z]').hasMatch(value)) {
      return 'Password must contain at least one uppercase letter';
    }

    // Require at least one numeric digit from 0 to 9.
    if (!RegExp(r'[0-9]').hasMatch(value)) {
      return 'Password must contain at least one number';
    }

    // Require at least one special punctuation character.
    if (!RegExp(r'[!@#$%^&*(),.?":{}|<>]').hasMatch(value)) {
      return 'Password must contain at least one special character';
    }

    return null;
  }

  // Ensures a generic input field such as Full Name or Confirm Password is not left blank.
  static String? validateRequired(String? value, String fieldName) {
    if (value == null || value.trim().isEmpty) {
      return '$fieldName is required';
    }
    return null;
  }
}
