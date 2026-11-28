import 'package:flutter_test/flutter_test.dart';
import 'package:smart_trip_ai/core/constants/api_constants.dart';
import 'package:smart_trip_ai/features/itinerary/models/trip_model.dart';

void main() {
  test('generation request serializes to the Express contract', () {
    const request = GenerateTripRequest(
      origin: ' Kathmandu ',
      destination: 'Pokhara',
      numberOfDays: 3,
      travelers: 2,
      budgetNpr: 30000,
      interests: ['nature', ' culture '],
      season: 'autumn',
    );

    expect(request.toJson(), {
      'origin': 'Kathmandu',
      'destination': 'Pokhara',
      'number_of_days': 3,
      'travelers': 2,
      'budget': 30000.0,
      'interests': ['nature', 'culture'],
      'season': 'autumn',
      'fare_type': 'normal',
    });
    expect(ApiConstants.generateTrip, '/trips/generate');
  });

  test(
    'trip model preserves nested itinerary, sources, allocation and unknown fees',
    () {
      final model = TripModel.fromJson({
        '_id': 'trip-1',
        'estimatedBudget': 14985,
        'budgetBreakdown': {'total': 14985, 'attractions': 0},
        'budgetAllocation': {'total': 30000},
        'aiResult': {
          'sources': {'transportation': 'dotm_official_fare'},
          'budget_optimization': {
            'price_sources': {
              'unpriced_attraction_ids': ['a1'],
            },
          },
        },
        'days': [
          {
            'day': 1,
            'activities': [
              {
                'attractionId': 'a1',
                'startTime': '09:00',
                'endTime': '11:00',
                'attractionFeeStatus': 'unknown',
              },
            ],
          },
        ],
      });

      final encoded = model.toJson();
      expect(model.id, 'trip-1');
      expect(
        model.days.single['activities'].single['attractionFeeStatus'],
        'unknown',
      );
      expect(encoded['budgetBreakdown']['total'], 14985);
      expect(encoded['budgetAllocation']['total'], 30000);
      expect(
        encoded['aiResult']['sources']['transportation'],
        'dotm_official_fare',
      );
    },
  );

  test('formatTripDisplayTitle strips Trip_Itinerary_N prefix in UI while keeping custom titles', () {
    expect(
      formatTripDisplayTitle({'title': 'Trip_Itinerary_7 (Pokhara)', 'destination': 'Pokhara'}),
      'Trip to Pokhara',
    );
    expect(
      formatTripDisplayTitle({'title': 'Trip_Itinerary_7', 'destination': 'Mustang'}),
      'Trip to Mustang',
    );
    expect(
      formatTripDisplayTitle({'title': 'My Family Adventure', 'destination': 'Pokhara'}),
      'My Family Adventure',
    );
  });
}
