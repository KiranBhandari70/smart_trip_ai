import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:smart_trip_ai/features/itinerary/widgets/itinerary_map_card.dart';

void main() {
  group('extractItineraryMapPins', () {
    test('extracts ordered activity pins with coordinates and optional hotel pin', () {
      final itinerary = {
        'destination': 'Pokhara',
        'days': [
          {
            'day': 1,
            'activities': [
              {
                'title': 'Phewa Lake Boating',
                'startTime': '9:00 AM',
                'endTime': '11:00 AM',
                'category': 'Nature',
                'estimatedCost': 500,
                'coordinates': {'latitude': 28.2096, 'longitude': 83.9596},
              },
              {
                'title': 'World Peace Pagoda',
                'startTime': '2:00 PM',
                'endTime': '4:00 PM',
                'category': 'Viewpoint',
                'estimatedCost': 0,
                'coordinates': {'latitude': 28.2010, 'longitude': 83.9440},
              },
            ],
          },
          {
            'day': 2,
            'activities': [
              {
                'title': 'Sarangkot Sunrise',
                'startTime': '6:00 AM',
                'endTime': '8:00 AM',
                'category': 'Viewpoint',
                'coordinates': {'latitude': 28.2442, 'longitude': 83.9486},
              },
            ],
          },
        ],
        'aiResult': {
          'accommodation': {
            'hotel_name': 'Hotel Fewa Heritage',
            'city': 'Pokhara',
            'latitude': 28.2115,
            'longitude': 83.9612,
          },
        },
      };

      final pins = extractItineraryMapPins(itinerary);
      expect(pins.length, 4);
      expect(pins[0].title, 'Phewa Lake Boating');
      expect(pins[0].dayNumber, 1);
      expect(pins[0].orderIndex, 1);
      expect(pins[0].timeRange, '9:00 AM - 11:00 AM');
      expect(pins[0].estimatedCost, 500);
      expect(pins[2].dayNumber, 2);
      expect(pins[3].isHotel, isTrue);
      expect(pins[3].title, 'Hotel Fewa Heritage');
    });

    test('falls back to destination center when activities lack coordinates', () {
      final itinerary = {
        'destination': 'Pokhara',
        'preferences': {
          'destination': 'Pokhara',
          'user_latitude': 28.2096,
          'user_longitude': 83.9856,
        },
        'days': [
          {
            'day': 1,
            'activities': [
              {'title': 'Unlocated Stop'},
            ],
          },
        ],
      };

      final pins = extractItineraryMapPins(itinerary);
      expect(pins.length, 1);
      expect(pins.first.isDestinationFallback, isTrue);
      expect(pins.first.title, 'Pokhara');
    });

    test('returns empty list when no valid coordinates exist', () {
      final pins = extractItineraryMapPins({'destination': 'Pokhara', 'days': []});
      expect(pins, isEmpty);
    });
  });

  testWidgets('ItineraryMapCard hides itself when there are no coordinates', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ItineraryMapCard(itinerary: {'destination': 'Pokhara', 'days': []}),
        ),
      ),
    );
    expect(find.textContaining('Suggested Locations Map'), findsNothing);
  });
}
