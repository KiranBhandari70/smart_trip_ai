// Secondary profile feature screens for the Smart Trip AI Flutter app.
// Contains My Wishlist (bucket-list Nepal destinations), AI Travel Personality & Recommendations,
// and Budget & Expenses analytics comparing estimated vs. GA-allocated travel costs.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../authentication/providers/auth_provider.dart';
import '../../itinerary/models/trip_model.dart';
import '../../itinerary/presentation/generate_trip_screen.dart';
import '../../itinerary/providers/trip_provider.dart';

// Screen where travelers manage their bucket-list Nepal destinations and target trip budgets.
class WishlistScreen extends StatefulWidget {
  const WishlistScreen({super.key});

  @override
  State<WishlistScreen> createState() => _WishlistScreenState();
}

// State class handling wishlist reading, custom destination dialog, quick-add chips, and deletion.
class _WishlistScreenState extends State<WishlistScreen> {
  // Curated list of popular Nepal destinations that users can add to their wishlist with one tap.
  static const List<Map<String, String>> _suggestedNepalGems = [
    {
      'name': 'Mustang',
      'region': 'Gandaki Province',
      'tag': 'Himalayan Desert & Culture',
      'budget': '35000',
    },
    {
      'name': 'Pokhara',
      'region': 'Kaski District',
      'tag': 'Lakes, Views & Adventure',
      'budget': '28000',
    },
    {
      'name': 'Chitwan',
      'region': 'Bagmati Province',
      'tag': 'Wildlife Safari & Tharu Culture',
      'budget': '25000',
    },
    {
      'name': 'Ilam',
      'region': 'Koshi Province',
      'tag': 'Rolling Tea Gardens & Mist',
      'budget': '26000',
    },
    {
      'name': 'Bhaktapur',
      'region': 'Kathmandu Valley',
      'tag': 'Living UNESCO Newa Heritage',
      'budget': '18000',
    },
    {
      'name': 'Lalitpur',
      'region': 'Patan Heritage Core',
      'tag': 'Sacred Arts, Courtyards & Food',
      'budget': '18000',
    },
  ];

  // Extracts saved wishlist items from the user profile, or returns two starter Nepal destinations.
  List<Map<String, dynamic>> _wishlistFromUser(Map<String, dynamic>? user) {
    final raw = user?['wishlist'];
    if (raw is List && raw.isNotEmpty) {
      return raw
          .whereType<Map>()
          .map((item) => Map<String, dynamic>.from(item))
          .toList();
    }
    return [
      {
        'name': 'Mustang (Jomsom & Muktinath)',
        'destination': 'Mustang',
        'tag': 'Adventure & Sacred Landscapes',
        'estimatedBudget': 35000,
      },
      {
        'name': 'Ilam & Kanyam Tea Estates',
        'destination': 'Ilam',
        'tag': 'Scenic Hills & Tea Culture',
        'estimatedBudget': 26000,
      },
    ];
  }

  // Saves the updated wishlist array to the user's profile via AuthProvider.
  Future<void> _saveWishlist(List<Map<String, dynamic>> items) async {
    await context.read<AuthProvider>().updateProfile({'wishlist': items});
  }

  // Shows a popup dialog where the user can type a custom destination, note, and NPR target budget.
  Future<void> _addDestinationDialog(
    List<Map<String, dynamic>> current,
  ) async {
    final nameCtrl = TextEditingController();
    final noteCtrl = TextEditingController();
    final budgetCtrl = TextEditingController(text: '30000');

    // Render form fields inside an AlertDialog and return the new wishlist map when "Add" is tapped.
    final added = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text("Add to Wishlist"),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: nameCtrl,
              decoration: const InputDecoration(
                labelText: "Destination (e.g. Pokhara, Mustang)",
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: noteCtrl,
              decoration: const InputDecoration(
                labelText: "Why do you want to visit?",
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: budgetCtrl,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(
                labelText: "Target Budget (NPR)",
                border: OutlineInputBorder(),
              ),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text("Cancel"),
          ),
          FilledButton(
            onPressed: () {
              if (nameCtrl.text.trim().isEmpty) return;
              Navigator.pop(context, {
                'name': nameCtrl.text.trim(),
                'destination': nameCtrl.text.trim(),
                'tag': noteCtrl.text.trim().isEmpty
                    ? 'Dream Nepal Destination'
                    : noteCtrl.text.trim(),
                'estimatedBudget':
                    int.tryParse(budgetCtrl.text.trim()) ?? 30000,
              });
            },
            child: const Text("Add"),
          ),
        ],
      ),
    );

    // Prepend the newly created item to the top of the wishlist and save it to the backend.
    if (added != null) {
      final updated = [added, ...current];
      await _saveWishlist(updated);
    }
  }

  // Builds the Wishlist screen showing saved bucket-list cards and quick-add destination chips.
  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final items = _wishlistFromUser(auth.user);

    return Scaffold(
      backgroundColor: const Color(0xFFF6F9FC),
      appBar: AppBar(
        title: const Text(
          "My Wishlist",
          style: TextStyle(fontWeight: FontWeight.w800),
        ),
        backgroundColor: Colors.white,
        foregroundColor: const Color(0xFF1A2B48),
        elevation: 0,
        // Top-right button to open the custom Add Destination dialog.
        actions: [
          IconButton(
            tooltip: "Add Destination",
            onPressed: () => _addDestinationDialog(items),
            icon: const Icon(Icons.add_circle_outline_rounded),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(18),
        children: [
          const Text(
            "Bucket-List Nepal Destinations",
            style: TextStyle(
              fontSize: 17,
              fontWeight: FontWeight.w800,
              color: Color(0xFF1A2B48),
            ),
          ),
          const SizedBox(height: 12),
          // Render one card per wishlist destination with heart icon, budget, Plan button, and Delete icon.
          for (int i = 0; i < items.length; i++)
            Container(
              margin: const EdgeInsets.only(bottom: 12),
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(18),
                border: Border.all(color: Colors.blueGrey.shade100),
              ),
              child: Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: const Color(0xFFE11D48).withValues(alpha: 0.1),
                      borderRadius: BorderRadius.circular(14),
                    ),
                    child: const Icon(
                      Icons.favorite_rounded,
                      color: Color(0xFFE11D48),
                    ),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          items[i]['name']?.toString() ?? 'Destination',
                          style: const TextStyle(
                            fontSize: 15,
                            fontWeight: FontWeight.w800,
                            color: Color(0xFF1A2B48),
                          ),
                        ),
                        const SizedBox(height: 3),
                        Text(
                          items[i]['tag']?.toString() ?? '',
                          style: TextStyle(
                            fontSize: 12,
                            color: Colors.blueGrey.shade600,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          "Target Budget: NPR ${items[i]['estimatedBudget'] ?? 30000}",
                          style: const TextStyle(
                            fontSize: 11.5,
                            fontWeight: FontWeight.w700,
                            color: Color(0xFF0D9488),
                          ),
                        ),
                      ],
                    ),
                  ),
                  // Opens the AI Trip Planner pre-filled with this wishlist destination and target budget.
                  FilledButton.tonal(
                    onPressed: () {
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (_) => GenerateTripScreen(
                            initialPreferences: {
                              'destination':
                                  items[i]['destination'] ?? items[i]['name'],
                              'budget': items[i]['estimatedBudget'] ?? 30000,
                            },
                          ),
                        ),
                      );
                    },
                    child: const Text("Plan"),
                  ),
                  // Removes this item from the wishlist and saves the updated list.
                  IconButton(
                    icon: const Icon(
                      Icons.delete_outline,
                      size: 20,
                      color: Colors.redAccent,
                    ),
                    onPressed: () async {
                      final next = List<Map<String, dynamic>>.from(items)
                        ..removeAt(i);
                      await _saveWishlist(next);
                    },
                  ),
                ],
              ),
            ),
          const SizedBox(height: 22),
          // Section below the wishlist offering one-tap ActionChips for popular Nepal destinations.
          const Text(
            "Quick-Add Curated Nepal Gems",
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w800,
              color: Color(0xFF1A2B48),
            ),
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: _suggestedNepalGems.map((gem) {
              return ActionChip(
                avatar: const Icon(Icons.add_location_alt_outlined, size: 16),
                label: Text("${gem['name']} · ${gem['tag']}"),
                // Only add the suggested gem if it is not already in the user's wishlist.
                onPressed: () async {
                  final exists = items.any(
                    (e) =>
                        e['destination']?.toString().toLowerCase() ==
                        gem['name']!.toLowerCase(),
                  );
                  if (!exists) {
                    await _saveWishlist([
                      ...items,
                      {
                        'name': gem['name'],
                        'destination': gem['name'],
                        'tag': gem['tag'],
                        'estimatedBudget': int.tryParse(gem['budget']!) ?? 28000,
                      },
                    ]);
                  }
                },
              );
            }).toList(),
          ),
        ],
      ),
    );
  }
}

// Detail screen displaying either the user's AI Travel Personality breakdown or AI Recommendations.
class AiPersonalizationDetailScreen extends StatelessWidget {
  final String mode;
  final String personalityLabel;
  final Map<String, int> interestCounts;

  const AiPersonalizationDetailScreen({
    super.key,
    required this.mode,
    required this.personalityLabel,
    required this.interestCounts,
  });

  // Builds the AI persona banner, optional interest progress bars, and tailored Nepal trip cards.
  @override
  Widget build(BuildContext context) {
    final isPersonality = mode == 'personality';
    // Gather up to four top travel interests, or fall back to balanced default interests.
    final topInterests = interestCounts.keys.take(4).toList();
    if (topInterests.isEmpty) {
      topInterests.addAll(['nature', 'culture', 'heritage']);
    }

    // Curated Nepal itinerary suggestions with match scores, highlights, days, and NPR budgets.
    final recommendations = [
      {
        'destination': 'Pokhara & Sarangkot',
        'match': '98% AI Match',
        'highlights':
            'Phewa Lake boating, Annapurna sunrise viewpoint, World Peace Pagoda hike & Thakali dining',
        'budget': 28000,
        'days': 3,
      },
      {
        'destination': 'Chitwan (Sauraha & Rapti)',
        'match': '95% AI Match',
        'highlights':
            'Community forest safari, canoeing, Bishazari Tal wetland & Tharu cultural evening',
        'budget': 26000,
        'days': 3,
      },
      {
        'destination': 'Mustang (Jomsom, Marpha & Muktinath)',
        'match': '93% AI Match',
        'highlights':
            'Kali Gandaki valley, Thakali apple orchards in Marpha, Kagbeni & sacred Muktinath temple',
        'budget': 38000,
        'days': 4,
      },
      {
        'destination': 'Ilam & Shree Antu Danda',
        'match': '91% AI Match',
        'highlights':
            'Kanyam tea gardens, Mai Pokhari Ramsar wetland & Kanchenjunga sunrise views',
        'budget': 25000,
        'days': 3,
      },
    ];

    return Scaffold(
      backgroundColor: const Color(0xFFF6F9FC),
      appBar: AppBar(
        title: Text(
          isPersonality ? "AI Travel Personality" : "AI Recommendations",
          style: const TextStyle(fontWeight: FontWeight.w800),
        ),
        backgroundColor: Colors.white,
        foregroundColor: const Color(0xFF1A2B48),
        elevation: 0,
      ),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          // Top gradient banner displaying the user's computed AI Travel Persona title.
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [Color(0xFF1E3A8A), Color(0xFF0D9488)],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(22),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  "YOUR AI TRAVEL PERSONA",
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w800,
                    color: Colors.amberAccent,
                    letterSpacing: 1.1,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  personalityLabel,
                  style: const TextStyle(
                    fontSize: 24,
                    fontWeight: FontWeight.w900,
                    color: Colors.white,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  "Derived from your most frequent chat conversations, interest selections, and saved Nepal itineraries.",
                  style: TextStyle(
                    fontSize: 13,
                    color: Colors.white.withValues(alpha: 0.88),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),
          // When opened in personality mode, show horizontal progress bars for each interest category.
          if (isPersonality) ...[
            Container(
              padding: const EdgeInsets.all(18),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(20),
                border: Border.all(color: Colors.blueGrey.shade100),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    "Interest Frequency from Your Chats & Trips",
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w800,
                      color: Color(0xFF1A2B48),
                    ),
                  ),
                  const SizedBox(height: 14),
                  for (final entry in (interestCounts.isNotEmpty
                          ? interestCounts.entries
                          : {'nature': 4, 'culture': 3, 'adventure': 2}
                                .entries))
                    Padding(
                      padding: const EdgeInsets.only(bottom: 12),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Text(
                                entry.key[0].toUpperCase() +
                                    entry.key.substring(1),
                                style: const TextStyle(
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                              Text(
                                "${entry.value} trip mentions",
                                style: TextStyle(
                                  fontSize: 12,
                                  color: Colors.blueGrey.shade600,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 6),
                          ClipRRect(
                            borderRadius: BorderRadius.circular(8),
                            child: LinearProgressIndicator(
                              value: (entry.value / 6).clamp(0.2, 1.0),
                              minHeight: 8,
                              backgroundColor: Colors.blueGrey.shade50,
                              color: const Color(0xFF0D9488),
                            ),
                          ),
                        ],
                      ),
                    ),
                ],
              ),
            ),
            const SizedBox(height: 20),
          ],
          // List of AI-matched Nepal recommendations with a shortcut button to generate each itinerary.
          const Text(
            "Personalized Nepal Recommendations",
            style: TextStyle(
              fontSize: 17,
              fontWeight: FontWeight.w800,
              color: Color(0xFF1A2B48),
            ),
          ),
          const SizedBox(height: 12),
          for (final rec in recommendations)
            Container(
              margin: const EdgeInsets.only(bottom: 14),
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(18),
                border: Border.all(color: Colors.blueGrey.shade100),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Text(
                          rec['destination'] as String,
                          style: const TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.w800,
                            color: Color(0xFF1A2B48),
                          ),
                        ),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 10,
                          vertical: 4,
                        ),
                        decoration: BoxDecoration(
                          color: const Color(0xFF0D9488).withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(12),
                        ),
                        child: Text(
                          rec['match'] as String,
                          style: const TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w800,
                            color: Color(0xFF0D9488),
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text(
                    rec['highlights'] as String,
                    style: TextStyle(
                      fontSize: 13,
                      color: Colors.blueGrey.shade700,
                    ),
                  ),
                  const SizedBox(height: 12),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        "${rec['days']} Days · ~NPR ${rec['budget']}",
                        style: const TextStyle(
                          fontSize: 12.5,
                          fontWeight: FontWeight.w700,
                          color: Color(0xFF1E3A8A),
                        ),
                      ),
                      // Navigates to GenerateTripScreen pre-loaded with this recommendation's parameters.
                      FilledButton.tonalIcon(
                        onPressed: () {
                          Navigator.push(
                            context,
                            MaterialPageRoute(
                              builder: (_) => GenerateTripScreen(
                                initialPreferences: {
                                  'destination': (rec['destination'] as String)
                                      .split(' ')
                                      .first,
                                  'number_of_days': rec['days'],
                                  'budget': rec['budget'],
                                  'interests': topInterests,
                                },
                              ),
                            ),
                          );
                        },
                        icon: const Icon(Icons.auto_awesome, size: 16),
                        label: const Text("Plan This Trip"),
                      ),
                    ],
                  ),
                ],
              ),
            ),
        ],
      ),
    );
  }
}

// Budget analytics screen summarizing estimated costs, GA allocations, and category spending across trips.
class BudgetExpensesScreen extends StatelessWidget {
  const BudgetExpensesScreen({super.key});

  // Aggregates spending numbers across all saved itineraries and builds the budget breakdown UI.
  @override
  Widget build(BuildContext context) {
    final trips = context
        .watch<TripProvider>()
        .userTrips
        .whereType<Map>()
        .map((t) => Map<String, dynamic>.from(t))
        .toList();

    // Running totals for overall estimated budget, GA allocation, and the four expense categories.
    double totalEstimated = 0;
    double totalAllocated = 0;
    double hotelTotal = 0;
    double foodTotal = 0;
    double transportTotal = 0;
    double attractionsTotal = 0;

    // Loop through every saved trip to sum its estimated cost and category-level breakdown.
    for (final trip in trips) {
      final est = trip['estimatedBudget'];
      if (est is num) totalEstimated += est.toDouble();
      final alloc = trip['budgetAllocation'];
      if (alloc is Map && alloc['total'] is num) {
        totalAllocated += (alloc['total'] as num).toDouble();
      } else if (est is num) {
        totalAllocated += est.toDouble();
      }
      final bd = trip['budgetBreakdown'];
      if (bd is Map) {
        if (bd['accommodation'] is num) {
          hotelTotal += (bd['accommodation'] as num).toDouble();
        }
        if (bd['food'] is num) foodTotal += (bd['food'] as num).toDouble();
        if (bd['transport'] is num) {
          transportTotal += (bd['transport'] as num).toDouble();
        }
        if (bd['attractions'] is num) {
          attractionsTotal += (bd['attractions'] as num).toDouble();
        }
      }
    }

    return Scaffold(
      backgroundColor: const Color(0xFFF6F9FC),
      appBar: AppBar(
        title: const Text(
          "Budget & Expenses",
          style: TextStyle(fontWeight: FontWeight.w800),
        ),
        backgroundColor: Colors.white,
        foregroundColor: const Color(0xFF1A2B48),
        elevation: 0,
      ),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          // Summary gradient card comparing total baseline estimated spend against GA budget allocation.
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [Color(0xFF0F2942), Color(0xFF136F63)],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(22),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  "ESTIMATED VS. OPTIMIZED EXPENDITURE",
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w800,
                    color: Colors.tealAccent,
                    letterSpacing: 1,
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            "Baseline Estimated",
                            style: TextStyle(
                              fontSize: 12,
                              color: Colors.white.withValues(alpha: 0.75),
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            "NPR ${totalEstimated.round()}",
                            style: const TextStyle(
                              fontSize: 20,
                              fontWeight: FontWeight.w900,
                              color: Colors.white,
                            ),
                          ),
                        ],
                      ),
                    ),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            "GA Budget Allocation",
                            style: TextStyle(
                              fontSize: 12,
                              color: Colors.white.withValues(alpha: 0.75),
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            "NPR ${totalAllocated.round()}",
                            style: const TextStyle(
                              fontSize: 20,
                              fontWeight: FontWeight.w900,
                              color: Colors.amberAccent,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),
          // White card listing cumulative spending across Accommodation, Food, Transport, and Attractions.
          Container(
            padding: const EdgeInsets.all(18),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(18),
              border: Border.all(color: Colors.blueGrey.shade100),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  "Cumulative Category Breakdown",
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w800,
                    color: Color(0xFF1A2B48),
                  ),
                ),
                const SizedBox(height: 12),
                _expenseRow("🏨 Accommodation", hotelTotal),
                _expenseRow("🍛 Local Food & Dining", foodTotal),
                _expenseRow("🚍 Transportation Fares", transportTotal),
                _expenseRow("🎟️ Attractions & Activities", attractionsTotal),
              ],
            ),
          ),
          const SizedBox(height: 20),
          // Trip-by-trip comparison list showing each saved itinerary's requested vs. estimated budget.
          const Text(
            "Trip-by-Trip Budget Comparison",
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w800,
              color: Color(0xFF1A2B48),
            ),
          ),
          const SizedBox(height: 10),
          if (trips.isEmpty)
            const Padding(
              padding: EdgeInsets.all(20),
              child: Text("No saved trips yet to compare budgets."),
            )
          else
            for (final trip in trips)
              Container(
                margin: const EdgeInsets.only(bottom: 10),
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(color: Colors.blueGrey.shade100),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            formatTripDisplayTitle(trip, fallback: 'Trip'),
                            style: const TextStyle(
                              fontWeight: FontWeight.w700,
                              color: Color(0xFF1A2B48),
                            ),
                          ),
                          Text(
                            "Requested: NPR ${trip['preferences'] is Map ? (trip['preferences']['budget'] ?? trip['estimatedBudget']) : trip['estimatedBudget']}",
                            style: TextStyle(
                              fontSize: 12,
                              color: Colors.blueGrey.shade600,
                            ),
                          ),
                        ],
                      ),
                    ),
                    Text(
                      "Est: NPR ${trip['estimatedBudget'] ?? 0}",
                      style: const TextStyle(
                        fontWeight: FontWeight.w800,
                        color: Color(0xFF0D9488),
                      ),
                    ),
                  ],
                ),
              ),
        ],
      ),
    );
  }

  // Helper row displaying one spending category label on the left and its rounded NPR amount on the right.
  Widget _expenseRow(String label, double amount) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: const TextStyle(fontWeight: FontWeight.w600)),
          Text(
            "NPR ${amount.round()}",
            style: const TextStyle(
              fontWeight: FontWeight.w800,
              color: Color(0xFF1E3A8A),
            ),
          ),
        ],
      ),
    );
  }
}
