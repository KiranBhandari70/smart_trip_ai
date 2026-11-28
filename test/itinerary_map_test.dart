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

    test('maps all 7 days, de-overlaps stacked attractions, and keeps hotel pin even without scraped hotel coords', () {
      final days = List.generate(7, (i) {
        final dayNum = i + 1;
        return {
          'day': dayNum,
          'activities': [
            {
              'title': 'Morning Stop Day $dayNum',
              'startTime': '9:00 AM',
              'endTime': '10:30 AM',
              'coordinates': {'latitude': 28.2096, 'longitude': 83.9596},
            },
            {
              'title': 'Midday Stop Day $dayNum',
              'startTime': '11:00 AM',
              'endTime': '12:30 PM',
              'coordinates': {'latitude': 28.2096, 'longitude': 83.9596},
            },
            {
              'title': 'Afternoon Stop Day $dayNum',
              'startTime': '2:00 PM',
              'endTime': '3:30 PM',
            },
          ],
        };
      });

      final pins = extractItineraryMapPins({
        'destination': 'Pokhara',
        'days': days,
        'accommodation': {
          'hotel_name': 'Om Guest House',
          'city': 'Pokhara',
        },
      });

      final stopPins = pins.where((p) => !p.isHotel).toList();
      final hotelPins = pins.where((p) => p.isHotel).toList();
      final mappedDays = stopPins.map((p) => p.dayNumber).toSet();

      expect(stopPins.length, 21);
      expect(mappedDays, {1, 2, 3, 4, 5, 6, 7});
      expect(hotelPins.length, 1);
      expect(hotelPins.first.title, 'Om Guest House');
    });

    test('sortScheduleChronologically places 12:30 PM lunch before 2:00 PM activity', () {
      final sorted = sortScheduleChronologically([
        {'startTime': '7:30 AM', 'title': 'Breakfast', 'kind': 'meal'},
        {'startTime': '9:30 AM', 'title': 'Morning Stop', 'kind': 'activity'},
        {'startTime': '2:00 PM', 'title': 'Afternoon Stop', 'kind': 'activity'},
        {'startTime': '12:30 PM', 'title': 'Lunch & Midday Break', 'kind': 'meal'},
        {'startTime': '7:00 PM', 'title': 'Dinner', 'kind': 'meal'},
      ]);

      expect(
        sorted.map((s) => s['title']).toList(),
        [
          'Breakfast',
          'Morning Stop',
          'Lunch & Midday Break',
          'Afternoon Stop',
          'Dinner',
        ],
      );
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
