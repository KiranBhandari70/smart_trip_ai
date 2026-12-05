// This reusable input widget wraps Flutter's TextFormField with consistent borders, icons, and styling.
// For password fields, it automatically adds an eye icon button to show or hide the typed password.

import 'package:flutter/material.dart';

// Stateful widget configuring hints, labels, prefix icon, validation, and password obscuring.
class CustomTextField extends StatefulWidget {
  // Configurable properties passed in by parent forms such as Login and Register screens.
  final TextEditingController? controller;
  final String hintText;
  final String? labelText;
  final IconData? prefixIcon;
  final bool obscureText;
  final String? Function(String?)? validator;
  final TextInputType keyboardType;
  final TextInputAction? textInputAction;
  final void Function(String)? onChanged;

  const CustomTextField({
    super.key,
    this.controller,
    required this.hintText,
    this.labelText,
    this.prefixIcon,
    this.obscureText = false,
    this.validator,
    this.keyboardType = TextInputType.text,
    this.textInputAction,
    this.onChanged,
  });

  @override
  State<CustomTextField> createState() => _CustomTextFieldState();
}

// State class that tracks whether password characters are currently hidden or visible.
class _CustomTextFieldState extends State<CustomTextField> {
  // Boolean flag toggled when the user taps the password visibility eye icon.
  late bool _hidePassword;

  // Initializes _hidePassword based on whether obscureText was enabled on the widget.
  @override
  void initState() {
    super.initState();
    _hidePassword = widget.obscureText;
  }

  // Builds the styled TextFormField with rounded borders, prefix icon, and optional visibility toggle.
  @override
  Widget build(BuildContext context) {
    return TextFormField(
      controller: widget.controller,
      obscureText: _hidePassword,
      validator: widget.validator,
      cursorColor: Theme.of(context).primaryColorDark,
      style: const TextStyle(
        fontSize: 13,
      ),
      keyboardType: widget.keyboardType,
      textInputAction: widget.textInputAction,
      onChanged: widget.onChanged,
      decoration: InputDecoration(
        hintText: widget.hintText,
        labelText: widget.labelText ?? widget.hintText,
        prefixIcon: widget.prefixIcon != null
            ? Icon(widget.prefixIcon) : null,
        prefixIconColor: Colors.green,
        // Show an eye toggle button on the right side only when this is a password input.
        suffixIcon: widget.obscureText ? IconButton(
          icon: Icon(
            _hidePassword ? Icons.visibility_off : Icons.visibility,),

          onPressed: () {
            setState(() {
              _hidePassword = !_hidePassword;}
            );
            },
        ) : null,

        // Rounded outline borders for default, enabled, and focused input states.
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
        ),

        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(
            color: Colors.black12,
          ),
        ),

        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide(
            color: Theme.of(context).primaryColorDark,
          ),
        ),

      ),
    );
  }
}
