// About Smart Trip AI information screen in the Settings feature.
// Presents the project's vision, mission, effective date, and explanation of how
// AI-driven budget-aware itinerary generation helps students and travelers.
import 'package:flutter/material.dart';
import 'package:smart_trip_ai/shared/widgets/card.dart';
import '../../shared/widgets/app_background.dart';

// Stateful screen widget that displays the "About Smart Trip AI" vision and mission card.
class AppInfo extends StatefulWidget {
  const AppInfo({super.key});

  @override
  State<AppInfo> createState() => _AppInfoState();
}

// State class that renders the scrollable information card over the shared app background.
class _AppInfoState extends State<AppInfo> {

  // Builds the SafeArea scrollable layout containing the Smart Trip AI overview card.
  @override
  Widget build(BuildContext context) {
    return Scaffold(
        body: AppBackground(
            child: SafeArea(child: SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: Column(
                children: [
                  // Styled shared card holding the title, effective date, and full mission statement.
                  Cards(
                    child: Form(
                      child: Column(
                          children: [
                            // Heading displaying the application name and section purpose.
                            const Text(
                              "Smart Trip AI — Vision and Mission",
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w800,
                              ),
                            ),

                            const SizedBox(height: 2),

                            // Subtitle showing when this vision statement took effect.
                            const Text(
                              "Effective Date: 1st June, 2026 ",
                              style: TextStyle(fontSize: 11,),
                            ),

                            const SizedBox(height: 16),

                            // Detailed explanation of the problem solved by Smart Trip AI and its AI approach.
                            const Text(
                              '''
                              Smart Trip AI is an AI based travel itinerary planning application which solves the complexity of decision-making in modern travelling while being conscious about user budget. 
                              
                              Most travelers rely on multiple platforms just to complete a single destination, accommodation and plan the activities for the whole Trip. 
                              
                              The use of multiple platforms results in ineffective decision making and poor travel itineraries ruining the trip journey. 
                              
                              The Students, first-time travellers/tourists, and budget-travelers mostly face these challenges. 
                              
                              The aim of Smart Trip AI is to provide a single platform to generate a personalized travel itinerary while being aware of user preferences and budget. 
                              
                              Smart Trip AI used AI-based recommendation techniques to analyze travel budgets, travel interest, destination types, duration, and activities. 
                              
                              Based on these inputs, Smart Trip AI generates an itinerary for the whole duration of trip including the accommodation, planning the activities and must visit nearby places while being aware of user’s budget. 
                              
                              By integrating multiple components relating to travelling, this application reduces manual effort and time and enhances the overall experience of trip. 
                              
                              The expected result of this application is to enhance the travel planning and experience by generating editable travel itinerary within user’s budget option. 
                              
                              Smart Trip AI reduces the burden of travel plans by recommending the best option that is suitable for the user. 
                              
                              Overall, the system shows that the use of Artificial Intelligence in travel planning can help to improve the best experience and options on a trip for budget travelers.
                              
                              '''
                              ,style: TextStyle(fontSize: 11,),
                              textAlign: TextAlign.justify,
                            )
                          ]
                      ),
                    ),
                  ),
                ],
              ),
            ),
            )
        )
    );
  }
}
