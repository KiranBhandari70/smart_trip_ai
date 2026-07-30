import 'package:flutter/material.dart';

class PDF_Preview extends StatefulWidget {
  const PDF_Preview({super.key});

  @override
  State<PDF_Preview> createState() => _PDF_PreviewState();
}

class _PDF_PreviewState extends State<PDF_Preview> {

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
          child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          )
      )
    );
    }
}
