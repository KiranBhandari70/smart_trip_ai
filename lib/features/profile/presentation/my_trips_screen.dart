import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../authentication/providers/auth_provider.dart';
import '../../itinerary/presentation/generate_trip_screen.dart';
import '../../itinerary/providers/trip_provider.dart';
import '../../itinerary/widgets/itinerary_card.dart';

class MyTripsScreen extends StatefulWidget {
  final int initialTabIndex;

  const MyTripsScreen({super.key, this.initialTabIndex = 0});

  @override
  State<MyTripsScreen> createState() => _MyTripsScreenState();
}

class _MyTripsScreenState extends State<MyTripsScreen>
    with SingleTickerProviderStateMixin {
  late TabController _tabController;

  static const List<Map<String, dynamic>> _tabs = [
    {
      'key': 'upcoming',
      'label': 'Upcoming',
      'icon': Icons.flight_takeoff_rounded,
      'emptyTitle': 'No upcoming trips yet',
      'emptySubtitle': 'Plan a new Nepal itinerary to see it here.',
    },
    {
      'key': 'completed',
      'label': 'Completed',
      'icon': Icons.check_circle_outline_rounded,
      'emptyTitle': 'No completed trips yet',
      'emptySubtitle':
          'Mark an upcoming trip as Completed after your journey.',
    },
    {
      'key': 'draft',
      'label': 'Drafts',
      'icon': Icons.edit_note_rounded,
      'emptyTitle': 'No draft itineraries',
      'emptySubtitle':
          'Move trips you are still customizing into Drafts.',
    },
    {
      'key': 'archived',
      'label': 'Archived',
      'icon': Icons.inventory_2_outlined,
      'emptyTitle': 'No archived trips',
      'emptySubtitle': 'Past itineraries you archive will be stored here.',
    },
  ];

  @override
  void initState() {
    super.initState();
    _tabController = TabController(
      length: _tabs.length,
      vsync: this,
      initialIndex: widget.initialTabIndex.clamp(0, _tabs.length - 1),
    );
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _refreshTrips();
    });
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _refreshTrips() async {
    final token = context.read<AuthProvider>().token;
    if (token != null) {
      await context.read<TripProvider>().fetchUserTrips(token);
    }
  }

  String _normalizedStatus(Map<String, dynamic> trip) {
    final raw = trip['status']?.toString().trim().toLowerCase() ?? 'saved';
    if (raw == 'saved' || raw == 'upcoming') return 'upcoming';
    if (raw == 'completed' || raw == 'draft' || raw == 'archived') return raw;
    return 'upcoming';
  }

  Future<void> _changeTripStatus(
    Map<String, dynamic> trip,
    String newStatus,
  ) async {
    final tripId = trip['_id']?.toString();
    final token = context.read<AuthProvider>().token;
    if (tripId == null || token == null) return;

    final result = await context.read<TripProvider>().updateTrip(
      tripId,
      {'status': newStatus},
      token,
    );

    if (!mounted) return;
    if (result['success'] == true) {
      final label = newStatus[0].toUpperCase() + newStatus.substring(1);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Moved trip to $label ✨')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF6F9FC),
      appBar: AppBar(
        title: const Text(
          "My Trips",
          style: TextStyle(fontWeight: FontWeight.w800),
        ),
        centerTitle: true,
        backgroundColor: Colors.white,
        elevation: 0,
        foregroundColor: const Color(0xFF1A2B48),
        actions: [
          IconButton(
            tooltip: "Plan New Trip",
            onPressed: () {
              Navigator.push(
                context,
                MaterialPageRoute(builder: (_) => const GenerateTripScreen()),
              );
            },
            icon: const Icon(Icons.add_circle_outline_rounded),
          ),
        ],
        bottom: TabBar(
          controller: _tabController,
          isScrollable: true,
          tabAlignment: TabAlignment.start,
          labelColor: const Color(0xFF1E3A8A),
          unselectedLabelColor: Colors.blueGrey.shade500,
          indicatorColor: const Color(0xFF1E3A8A),
          labelStyle: const TextStyle(
            fontWeight: FontWeight.w700,
            fontSize: 13,
          ),
          tabs: _tabs
              .map(
                (tab) => Tab(
                  icon: Icon(tab['icon'] as IconData, size: 18),
                  text: tab['label'] as String,
                ),
              )
              .toList(),
        ),
      ),
      body: Consumer<TripProvider>(
        builder: (context, provider, _) {
          if (provider.isLoading && provider.userTrips.isEmpty) {
            return const Center(child: CircularProgressIndicator());
          }

          final allTrips = provider.userTrips
              .whereType<Map>()
              .map((t) => Map<String, dynamic>.from(t))
              .toList();

          return TabBarView(
            controller: _tabController,
            children: _tabs.map((tab) {
              final tabKey = tab['key'] as String;
              final filtered = allTrips
                  .where((t) => _normalizedStatus(t) == tabKey)
                  .toList();

              if (filtered.isEmpty) {
                return _buildEmptyState(
                  icon: tab['icon'] as IconData,
                  title: tab['emptyTitle'] as String,
                  subtitle: tab['emptySubtitle'] as String,
                );
              }

              return RefreshIndicator(
                onRefresh: _refreshTrips,
                child: ListView.builder(
                  padding: const EdgeInsets.all(16),
                  itemCount: filtered.length,
                  itemBuilder: (context, index) {
                    final trip = filtered[index];
                    final currentStatus = _normalizedStatus(trip);
                    return Container(
                      margin: const EdgeInsets.only(bottom: 18),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Padding(
                            padding: const EdgeInsets.only(
                              left: 4,
                              right: 4,
                              bottom: 6,
                            ),
                            child: Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                _statusChip(currentStatus),
                                PopupMenuButton<String>(
                                  tooltip: "Change Trip Status",
                                  onSelected: (status) =>
                                      _changeTripStatus(trip, status),
                                  itemBuilder: (context) => const [
                                    PopupMenuItem(
                                      value: 'upcoming',
                                      child: Text('Mark as Upcoming'),
                                    ),
                                    PopupMenuItem(
                                      value: 'completed',
                                      child: Text('Mark as Completed'),
                                    ),
                                    PopupMenuItem(
                                      value: 'draft',
                                      child: Text('Move to Drafts'),
                                    ),
                                    PopupMenuItem(
                                      value: 'archived',
                                      child: Text('Move to Archived'),
                                    ),
                                  ],
                                  child: Container(
                                    padding: const EdgeInsets.symmetric(
                                      horizontal: 10,
                                      vertical: 5,
                                    ),
                                    decoration: BoxDecoration(
                                      color: Colors.white,
                                      borderRadius: BorderRadius.circular(12),
                                      border: Border.all(
                                        color: Colors.blueGrey.shade200,
                                      ),
                                    ),
                                    child: const Row(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        Icon(
                                          Icons.swap_horiz_rounded,
                                          size: 15,
                                          color: Color(0xFF1E3A8A),
                                        ),
                                        SizedBox(width: 4),
                                        Text(
                                          "Status",
                                          style: TextStyle(
                                            fontSize: 11.5,
                                            fontWeight: FontWeight.w700,
                                            color: Color(0xFF1E3A8A),
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ),
                          ItineraryCard(data: trip),
                        ],
                      ),
                    );
                  },
                ),
              );
            }).toList(),
          );
        },
      ),
    );
  }

  Widget _statusChip(String status) {
    final (label, color) = switch (status) {
      'completed' => ('COMPLETED', const Color(0xFF0D9488)),
      'draft' => ('DRAFT', const Color(0xFFD97706)),
      'archived' => ('ARCHIVED', Colors.blueGrey),
      _ => ('UPCOMING', const Color(0xFF2563EB)),
    };
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 10.5,
          fontWeight: FontWeight.w800,
          color: color,
          letterSpacing: 0.4,
        ),
      ),
    );
  }

  Widget _buildEmptyState({
    required IconData icon,
    required String title,
    required String subtitle,
  }) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: const Color(0xFF2563EB).withValues(alpha: 0.08),
                shape: BoxShape.circle,
              ),
              child: Icon(icon, size: 48, color: const Color(0xFF2563EB)),
            ),
            const SizedBox(height: 18),
            Text(
              title,
              style: const TextStyle(
                fontSize: 17,
                fontWeight: FontWeight.w800,
                color: Color(0xFF1A2B48),
              ),
            ),
            const SizedBox(height: 6),
            Text(
              subtitle,
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 13,
                color: Colors.blueGrey.shade600,
              ),
            ),
            const SizedBox(height: 20),
            FilledButton.icon(
              onPressed: () {
                Navigator.push(
                  context,
                  MaterialPageRoute(builder: (_) => const GenerateTripScreen()),
                );
              },
              icon: const Icon(Icons.explore_outlined),
              label: const Text("Plan a New Trip"),
            ),
          ],
        ),
      ),
    );
  }
}
