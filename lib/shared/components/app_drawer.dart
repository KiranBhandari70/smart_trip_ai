import 'package:flutter/material.dart';
import 'package:smart_trip_ai/shared/widgets/app_logo.dart';

class AppDrawer extends StatelessWidget {
  const AppDrawer({super.key});

  @override
  Widget build(BuildContext context) {
    return Drawer(
      child: SafeArea(
        child: Column(
          children: [
            const Padding(
              padding: EdgeInsets.all(5),
              child: Row(
                children: [
                  SizedBox(
                    child:AppLogo( width: 60),

                  ),

                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        "Smart Trip AI",
                        style: TextStyle(
                          fontSize: 20,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      Text("Welcome, Kiran "),
                    ],
                  )
                ],
              ),
            ),

            const Divider(),

            ListTile(
              leading: const Icon(Icons.chat_bubble_outline),
              title: const Text("New Chat"),
              onTap: () {
                Navigator.pop(context);
              },
            ),

            ListTile(
              leading: const Icon(Icons.history),
              title: const Text("Trip History"),
              onTap: () {},
            ),

            ListTile(
              leading: const Icon(Icons.bookmark_border),
              title: const Text("Saved Trips"),
              onTap: () {},
            ),

            ListTile(
              leading: const Icon(Icons.travel_explore),
              title: const Text("Planned Trips"),
              onTap: () {},
            ),

            ListTile(
              leading: const Icon(Icons.picture_as_pdf_outlined),
              title: const Text("Exported PDFs"),
              onTap: () {},
            ),

            const Spacer(),

            const Divider(),

            ListTile(
              leading: const Icon(Icons.settings_outlined),
              title: const Text("Settings"),
              onTap: () {},
            ),

            ListTile(
              leading: const Icon(Icons.logout),
              title: const Text("Logout"),
              onTap: () {},
            ),
          ],
        ),
      ),
    );
  }
}