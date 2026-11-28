import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

/// A single mappable stop extracted from a trip itinerary.
class TripMapPin {
  final String id;
  final String title;
  final String? location;
  final String? category;
  final String? timeRange;
  final double? estimatedCost;
  final int? dayNumber;
  final int orderIndex;
  final LatLng point;
  final bool isHotel;
  final bool isDestinationFallback;

  const TripMapPin({
    required this.id,
    required this.title,
    required this.point,
    required this.orderIndex,
    this.location,
    this.category,
    this.timeRange,
    this.estimatedCost,
    this.dayNumber,
    this.isHotel = false,
    this.isDestinationFallback = false,
  });
}

/// Extracts all valid map pins (activities, hotel if geocoded, or destination
/// fallback) from an itinerary map.
List<TripMapPin> extractItineraryMapPins(Map<String, dynamic> itinerary) {
  final pins = <TripMapPin>[];
  final seen = <String>{};

  double? asCoord(dynamic value) {
    if (value is num && value.isFinite) return value.toDouble();
    if (value is String) {
      final parsed = double.tryParse(value.trim());
      if (parsed != null && parsed.isFinite) return parsed;
    }
    return null;
  }

  bool isValidLatLng(double? lat, double? lng) {
    if (lat == null || lng == null) return false;
    if (lat == 0 && lng == 0) return false;
    return lat >= -90 && lat <= 90 && lng >= -180 && lng <= 180;
  }

  Map<String, dynamic> asMap(dynamic raw) {
    if (raw is Map<String, dynamic>) return raw;
    if (raw is Map) {
      return raw.map((k, v) => MapEntry(k.toString(), v));
    }
    return const {};
  }

  LatLng? extractPoint(Map<String, dynamic> item) {
    final coords = asMap(item['coordinates']);
    final lat = asCoord(
      coords['latitude'] ?? coords['lat'] ?? item['latitude'] ?? item['lat'],
    );
    final lng = asCoord(
      coords['longitude'] ??
          coords['lng'] ??
          coords['lon'] ??
          item['longitude'] ??
          item['lng'] ??
          item['lon'],
    );
    return isValidLatLng(lat, lng) ? LatLng(lat!, lng!) : null;
  }

  void addPin({
    required String title,
    required LatLng point,
    String? location,
    String? category,
    String? timeRange,
    double? estimatedCost,
    int? dayNumber,
    bool isHotel = false,
    bool isDestinationFallback = false,
  }) {
    final key =
        '${title.toLowerCase().trim()}_${point.latitude.toStringAsFixed(4)}_${point.longitude.toStringAsFixed(4)}';
    if (!seen.add(key)) return;
    pins.add(
      TripMapPin(
        id: '${pins.length}_$key',
        title: title,
        location: location,
        category: category,
        timeRange: timeRange,
        estimatedCost: estimatedCost,
        dayNumber: dayNumber,
        orderIndex: pins.length + 1,
        point: point,
        isHotel: isHotel,
        isDestinationFallback: isDestinationFallback,
      ),
    );
  }

  // 1. Primary source: itinerary['days'][i]['activities']
  final days = itinerary['days'] is List ? itinerary['days'] as List : const [];
  for (var i = 0; i < days.length; i++) {
    final dayMap = asMap(days[i]);
    if (dayMap.isEmpty) continue;
    final dayNum = (dayMap['day'] is num) ? (dayMap['day'] as num).toInt() : i + 1;
    final activities =
        dayMap['activities'] is List ? dayMap['activities'] as List : const [];
    for (final rawAct in activities) {
      final act = asMap(rawAct);
      if (act.isEmpty) continue;
      final point = extractPoint(act);
      if (point == null) continue;
      final start = act['startTime']?.toString().trim() ?? '';
      final end = act['endTime']?.toString().trim() ?? '';
      final timeRange = start.isNotEmpty && end.isNotEmpty
          ? '$start - $end'
          : (start.isNotEmpty ? start : null);
      addPin(
        title: act['title']?.toString().trim().isNotEmpty == true
            ? act['title'].toString().trim()
            : 'Stop ${pins.length + 1}',
        location: act['location']?.toString().trim(),
        category: act['category']?.toString().trim(),
        timeRange: timeRange,
        estimatedCost: asCoord(act['estimatedCost'] ?? act['estimated_cost_npr']),
        dayNumber: dayNum,
        point: point,
      );
    }
  }

  // 2. Fallback source: aiResult.final_itinerary.days (if activities lacked coords)
  final aiResult = asMap(itinerary['aiResult']);
  final finalItinerary = asMap(aiResult['final_itinerary']);
  if (pins.isEmpty && finalItinerary['days'] is List) {
    final aiDays = finalItinerary['days'] as List;
    for (var i = 0; i < aiDays.length; i++) {
      final dayMap = asMap(aiDays[i]);
      final dayNum =
          (dayMap['day'] is num) ? (dayMap['day'] as num).toInt() : i + 1;
      final items = dayMap['items'] is List ? dayMap['items'] as List : const [];
      for (final rawItem in items) {
        final item = asMap(rawItem);
        final point = extractPoint(item);
        if (point == null) continue;
        final start = item['start_time']?.toString().trim() ?? '';
        final end = item['end_time']?.toString().trim() ?? '';
        final timeRange = start.isNotEmpty && end.isNotEmpty
            ? '$start - $end'
            : (start.isNotEmpty ? start : null);
        addPin(
          title: item['attraction_name']?.toString().trim() ??
              item['title']?.toString().trim() ??
              'Stop ${pins.length + 1}',
          location: item['location']?.toString().trim(),
          category: item['category']?.toString().trim(),
          timeRange: timeRange,
          estimatedCost: asCoord(item['estimated_cost_npr']),
          dayNumber: dayNum,
          point: point,
        );
      }
    }
  }

  // 3. Optional hotel pin if accommodation has coordinates
  final accommodation = asMap(
    aiResult['accommodation'] ??
        finalItinerary['accommodation'] ??
        itinerary['accommodation'] ??
        itinerary['hotel'],
  );
  if (accommodation.isNotEmpty) {
    final hotelPoint = extractPoint(accommodation);
    if (hotelPoint != null) {
      addPin(
        title: accommodation['hotel_name']?.toString().trim() ??
            accommodation['name']?.toString().trim() ??
            'Recommended Stay',
        location: accommodation['city']?.toString().trim(),
        category: 'Accommodation',
        point: hotelPoint,
        isHotel: true,
      );
    }
  }

  // 4. Destination center fallback if no individual stops had coordinates
  if (pins.isEmpty) {
    final prefs = asMap(itinerary['preferences']);
    final lat = asCoord(
      prefs['user_latitude'] ??
          prefs['lat'] ??
          itinerary['latitude'] ??
          aiResult['input']?['user_latitude'],
    );
    final lng = asCoord(
      prefs['user_longitude'] ??
          prefs['lon'] ??
          itinerary['longitude'] ??
          aiResult['input']?['user_longitude'],
    );
    if (isValidLatLng(lat, lng)) {
      final dest = itinerary['destination']?.toString().trim() ??
          prefs['destination']?.toString().trim() ??
          'Suggested Destination';
      addPin(
        title: dest,
        category: 'Destination',
        point: LatLng(lat!, lng!),
        isDestinationFallback: true,
      );
    }
  }

  return pins;
}

class ItineraryMapCard extends StatefulWidget {
  final Map<String, dynamic> itinerary;

  /// When true, renders a compact non-interactive preview suitable for inline
  /// chat cards so scrolling and card taps remain smooth.
  final bool compact;

  const ItineraryMapCard({
    super.key,
    required this.itinerary,
    this.compact = false,
  });

  @override
  State<ItineraryMapCard> createState() => _ItineraryMapCardState();
}

class _ItineraryMapCardState extends State<ItineraryMapCard> {
  static const List<Color> _dayPalette = [
    Color(0xFF3949AB), // Indigo
    Color(0xFF00897B), // Teal
    Color(0xFFE65100), // Deep Orange
    Color(0xFF7B1FA2), // Purple
    Color(0xFF2E7D32), // Green
    Color(0xFFC2185B), // Pink
    Color(0xFF455A64), // Blue Grey
  ];

  final MapController _mapController = MapController();
  late List<TripMapPin> _allPins;
  bool _isMapReady = false;
  int? _selectedDay; // null => All Days
  TripMapPin? _selectedPin;

  @override
  void initState() {
    super.initState();
    _allPins = extractItineraryMapPins(widget.itinerary);
    if (_allPins.isNotEmpty) {
      _selectedPin = _allPins.first;
    }
  }

  @override
  void didUpdateWidget(covariant ItineraryMapCard oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.itinerary != widget.itinerary) {
      _allPins = extractItineraryMapPins(widget.itinerary);
      _selectedDay = null;
      _selectedPin = _allPins.isNotEmpty ? _allPins.first : null;
      if (_isMapReady && _allPins.isNotEmpty) {
        WidgetsBinding.instance.addPostFrameCallback(
          (_) => _fitPins(_visiblePins),
        );
      }
    }
  }

  List<int> get _availableDays {
    final days = _allPins
        .where((p) => p.dayNumber != null)
        .map((p) => p.dayNumber!)
        .toSet()
        .toList()
      ..sort();
    return days;
  }

  List<TripMapPin> get _visiblePins {
    if (_selectedDay == null) return _allPins;
    return _allPins
        .where((p) => p.dayNumber == _selectedDay || p.isHotel)
        .toList();
  }

  Color _colorForPin(TripMapPin pin) {
    if (pin.isHotel) return const Color(0xFFAD1457);
    if (pin.dayNumber == null) return _dayPalette.first;
    return _dayPalette[(pin.dayNumber! - 1) % _dayPalette.length];
  }

  LatLng _centerOf(List<TripMapPin> pins) {
    if (pins.isEmpty) return const LatLng(27.7172, 85.3240);
    final avgLat =
        pins.map((p) => p.point.latitude).reduce((a, b) => a + b) / pins.length;
    final avgLng =
        pins.map((p) => p.point.longitude).reduce((a, b) => a + b) /
            pins.length;
    return LatLng(avgLat, avgLng);
  }

  double _initialZoomFor(List<TripMapPin> pins) {
    if (pins.length <= 1) return 13.0;
    double minLat = pins.first.point.latitude;
    double maxLat = pins.first.point.latitude;
    double minLng = pins.first.point.longitude;
    double maxLng = pins.first.point.longitude;
    for (final p in pins) {
      if (p.point.latitude < minLat) minLat = p.point.latitude;
      if (p.point.latitude > maxLat) maxLat = p.point.latitude;
      if (p.point.longitude < minLng) minLng = p.point.longitude;
      if (p.point.longitude > maxLng) maxLng = p.point.longitude;
    }
    final span = (maxLat - minLat).abs() > (maxLng - minLng).abs()
        ? (maxLat - minLat).abs()
        : (maxLng - minLng).abs();
    if (span < 0.01) return 14.5;
    if (span < 0.04) return 13.2;
    if (span < 0.12) return 12.0;
    if (span < 0.35) return 10.5;
    return 9.0;
  }

  void _fitPins(List<TripMapPin> pins) {
    if (!_isMapReady || pins.isEmpty) return;
    try {
      if (pins.length == 1) {
        _mapController.move(pins.first.point, 13.5);
        return;
      }
      final bounds = LatLngBounds.fromPoints(pins.map((p) => p.point).toList());
      final latSpan = (bounds.north - bounds.south).abs();
      final lngSpan = (bounds.east - bounds.west).abs();
      if (latSpan < 1e-5 && lngSpan < 1e-5) {
        _mapController.move(bounds.center, 14.0);
        return;
      }
      _mapController.fitCamera(
        CameraFit.bounds(
          bounds: bounds,
          padding: const EdgeInsets.all(42),
          maxZoom: 15.0,
        ),
      );
    } catch (_) {
      // Ignore camera calls if the map controller is detaching or not yet laid out.
    }
  }

  void _focusPin(TripMapPin pin) {
    setState(() => _selectedPin = pin);
    if (!widget.compact && _isMapReady) {
      try {
        final currentZoom = _mapController.camera.zoom;
        _mapController.move(pin.point, currentZoom < 13.5 ? 14.0 : currentZoom);
      } catch (_) {}
    }
  }

  void _zoomBy(double delta) {
    if (!_isMapReady) return;
    try {
      _mapController.move(
        _mapController.camera.center,
        (_mapController.camera.zoom + delta).clamp(3.0, 18.0),
      );
    } catch (_) {}
  }

  List<Polyline> _buildDayPolylines(List<TripMapPin> visible) {
    final grouped = <int, List<LatLng>>{};
    for (final pin in visible) {
      if (pin.isHotel || pin.isDestinationFallback) continue;
      final dayKey = pin.dayNumber ?? 1;
      grouped.putIfAbsent(dayKey, () => []).add(pin.point);
    }
    return [
      for (final entry in grouped.entries)
        if (entry.value.length >= 2)
          Polyline(
            points: entry.value,
            strokeWidth: 3.0,
            color: _dayPalette[(entry.key - 1) % _dayPalette.length]
                .withValues(alpha: 0.7),
          ),
    ];
  }

  void _openFullScreenMap() {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => _FullScreenItineraryMapPage(
          itinerary: widget.itinerary,
          initialDay: _selectedDay,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (_allPins.isEmpty) return const SizedBox.shrink();

    final visible = _visiblePins;
    final dayPolylines = _buildDayPolylines(visible);
    final destination = widget.itinerary['destination']?.toString().trim();
    final days = _availableDays;

    return Container(
      padding: EdgeInsets.all(widget.compact ? 12 : 18),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.9),
        borderRadius: BorderRadius.circular(widget.compact ? 14 : 20),
        border: Border.all(color: Colors.indigo.shade100, width: 1.5),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                Icons.map_rounded,
                color: Colors.indigo.shade700,
                size: widget.compact ? 18 : 22,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      destination != null && destination.isNotEmpty
                          ? 'Suggested Locations Map — $destination'
                          : 'Suggested Locations Map',
                      style: TextStyle(
                        fontSize: widget.compact ? 13 : 16,
                        fontWeight: FontWeight.bold,
                        color: Colors.indigo.shade900,
                      ),
                    ),
                    Text(
                      '${visible.length} mapped location${visible.length == 1 ? '' : 's'}',
                      style: TextStyle(
                        fontSize: widget.compact ? 11 : 12,
                        color: Colors.black54,
                      ),
                    ),
                  ],
                ),
              ),
              if (!widget.compact) ...[
                IconButton(
                  tooltip: 'Fit all locations',
                  icon: const Icon(Icons.my_location, color: Colors.indigo),
                  onPressed: () => _fitPins(visible),
                ),
                IconButton(
                  tooltip: 'Full screen map',
                  icon: const Icon(Icons.fullscreen, color: Colors.indigo),
                  onPressed: _openFullScreenMap,
                ),
              ],
            ],
          ),
          if (!widget.compact && days.length > 1) ...[
            const SizedBox(height: 10),
            SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: Row(
                children: [
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: ChoiceChip(
                      label: const Text('All Days'),
                      selected: _selectedDay == null,
                      onSelected: (_) {
                        setState(() {
                          _selectedDay = null;
                          _selectedPin =
                              _allPins.isNotEmpty ? _allPins.first : null;
                        });
                        WidgetsBinding.instance.addPostFrameCallback(
                          (_) => _fitPins(_visiblePins),
                        );
                      },
                    ),
                  ),
                  for (final day in days)
                    Padding(
                      padding: const EdgeInsets.only(right: 8),
                      child: ChoiceChip(
                        avatar: CircleAvatar(
                          backgroundColor:
                              _dayPalette[(day - 1) % _dayPalette.length],
                          radius: 6,
                        ),
                        label: Text('Day $day'),
                        selected: _selectedDay == day,
                        onSelected: (_) {
                          setState(() {
                            _selectedDay = day;
                            final filtered = _visiblePins;
                            _selectedPin =
                                filtered.isNotEmpty ? filtered.first : null;
                          });
                          WidgetsBinding.instance.addPostFrameCallback(
                            (_) => _fitPins(_visiblePins),
                          );
                        },
                      ),
                    ),
                ],
              ),
            ),
          ],
          const SizedBox(height: 12),
          ClipRRect(
            borderRadius: BorderRadius.circular(14),
            child: SizedBox(
              height: widget.compact ? 185 : 300,
              width: double.infinity,
              child: Stack(
                children: [
                  FlutterMap(
                    mapController: _mapController,
                    options: MapOptions(
                      initialCenter: _centerOf(visible),
                      initialZoom: _initialZoomFor(visible),
                      minZoom: 3.0,
                      maxZoom: 18.0,
                      backgroundColor: const Color(0xFFE8EEF5),
                      interactionOptions: InteractionOptions(
                        flags: widget.compact
                            ? InteractiveFlag.none
                            : InteractiveFlag.all,
                      ),
                      onMapReady: () {
                        _isMapReady = true;
                        if (visible.length > 1) {
                          _fitPins(visible);
                        }
                      },
                    ),
                    children: [
                      TileLayer(
                        urlTemplate:
                            'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                        fallbackUrl:
                            'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}',
                        userAgentPackageName: 'com.smarttrip.ai',
                        maxNativeZoom: 19,
                        maxZoom: 19,
                      ),
                      if (dayPolylines.isNotEmpty)
                        PolylineLayer(
                          polylines: dayPolylines,
                        ),
                      MarkerLayer(
                        markers: [
                          for (final pin in visible)
                            Marker(
                              point: pin.point,
                              width: _selectedPin?.id == pin.id ? 44 : 36,
                              height: _selectedPin?.id == pin.id ? 44 : 36,
                              child: GestureDetector(
                                onTap: widget.compact
                                    ? null
                                    : () => _focusPin(pin),
                                child: AnimatedContainer(
                                  duration: const Duration(milliseconds: 180),
                                  decoration: BoxDecoration(
                                    color: _colorForPin(pin),
                                    shape: BoxShape.circle,
                                    border: Border.all(
                                      color: Colors.white,
                                      width: _selectedPin?.id == pin.id ? 3 : 2,
                                    ),
                                    boxShadow: const [
                                      BoxShadow(
                                        color: Colors.black26,
                                        blurRadius: 6,
                                        offset: Offset(0, 2),
                                      ),
                                    ],
                                  ),
                                  alignment: Alignment.center,
                                  child: pin.isHotel
                                      ? const Icon(
                                          Icons.hotel,
                                          color: Colors.white,
                                          size: 16,
                                        )
                                      : Text(
                                          '${pin.orderIndex}',
                                          style: const TextStyle(
                                            color: Colors.white,
                                            fontSize: 12,
                                            fontWeight: FontWeight.bold,
                                          ),
                                        ),
                                ),
                              ),
                            ),
                        ],
                      ),
                    ],
                  ),
                  if (!widget.compact)
                    Positioned(
                      right: 10,
                      bottom: 10,
                      child: Column(
                        children: [
                          _mapControlButton(
                            icon: Icons.add,
                            tooltip: 'Zoom in',
                            onTap: () => _zoomBy(1.0),
                          ),
                          const SizedBox(height: 6),
                          _mapControlButton(
                            icon: Icons.remove,
                            tooltip: 'Zoom out',
                            onTap: () => _zoomBy(-1.0),
                          ),
                        ],
                      ),
                    ),
                  Positioned(
                    left: 8,
                    bottom: 8,
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 6,
                        vertical: 2,
                      ),
                      decoration: BoxDecoration(
                        color: Colors.white.withValues(alpha: 0.8),
                        borderRadius: BorderRadius.circular(6),
                      ),
                      child: const Text(
                        '© OpenStreetMap',
                        style: TextStyle(fontSize: 9, color: Colors.black54),
                      ),
                    ),
                  ),
                  if (widget.compact)
                    Positioned(
                      right: 8,
                      bottom: 8,
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 4,
                        ),
                        decoration: BoxDecoration(
                          color: Colors.indigo.shade700.withValues(alpha: 0.9),
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: const Text(
                          'Tap to explore map',
                          style: TextStyle(
                            fontSize: 10,
                            color: Colors.white,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
          if (!widget.compact && _selectedPin != null) ...[
            const SizedBox(height: 12),
            _buildSelectedPinBanner(_selectedPin!),
          ],
          if (!widget.compact && visible.length > 1) ...[
            const SizedBox(height: 10),
            SizedBox(
              height: 36,
              child: ListView.separated(
                scrollDirection: Axis.horizontal,
                itemCount: visible.length,
                separatorBuilder: (_, _) => const SizedBox(width: 8),
                itemBuilder: (context, index) {
                  final pin = visible[index];
                  final selected = _selectedPin?.id == pin.id;
                  final color = _colorForPin(pin);
                  return ActionChip(
                    avatar: CircleAvatar(
                      backgroundColor: color,
                      radius: 10,
                      child: pin.isHotel
                          ? const Icon(
                              Icons.hotel,
                              size: 11,
                              color: Colors.white,
                            )
                          : Text(
                              '${pin.orderIndex}',
                              style: const TextStyle(
                                fontSize: 10,
                                color: Colors.white,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                    ),
                    label: Text(
                      pin.title,
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight:
                            selected ? FontWeight.bold : FontWeight.normal,
                        color: selected ? Colors.indigo.shade900 : Colors.black87,
                      ),
                    ),
                    backgroundColor: selected
                        ? Colors.indigo.shade50
                        : Colors.grey.shade100,
                    side: BorderSide(
                      color: selected ? color : Colors.grey.shade300,
                    ),
                    onPressed: () => _focusPin(pin),
                  );
                },
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _mapControlButton({
    required IconData icon,
    required String tooltip,
    required VoidCallback onTap,
  }) {
    return Material(
      color: Colors.white.withValues(alpha: 0.92),
      elevation: 2,
      borderRadius: BorderRadius.circular(8),
      child: InkWell(
        borderRadius: BorderRadius.circular(8),
        onTap: onTap,
        child: Tooltip(
          message: tooltip,
          child: SizedBox(
            width: 32,
            height: 32,
            child: Icon(icon, size: 18, color: Colors.indigo.shade800),
          ),
        ),
      ),
    );
  }

  Widget _buildSelectedPinBanner(TripMapPin pin) {
    final color = _colorForPin(pin);
    final details = <String>[
      if (pin.dayNumber != null) 'Day ${pin.dayNumber}',
      if (pin.timeRange != null && pin.timeRange!.isNotEmpty) pin.timeRange!,
      if (pin.category != null && pin.category!.isNotEmpty) pin.category!,
      if (pin.estimatedCost != null)
        pin.estimatedCost! <= 0
            ? 'Free'
            : 'NPR ${pin.estimatedCost!.round()}',
    ];

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withValues(alpha: 0.3)),
      ),
      child: Row(
        children: [
          CircleAvatar(
            backgroundColor: color,
            radius: 15,
            child: pin.isHotel
                ? const Icon(Icons.hotel, size: 16, color: Colors.white)
                : Text(
                    '${pin.orderIndex}',
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 12,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  pin.title,
                  style: TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.bold,
                    color: Colors.indigo.shade900,
                  ),
                ),
                if (details.isNotEmpty) ...[
                  const SizedBox(height: 2),
                  Text(
                    details.join(' · '),
                    style: const TextStyle(fontSize: 12, color: Colors.black54),
                  ),
                ],
                if (pin.location != null &&
                    pin.location!.isNotEmpty &&
                    pin.location!.toLowerCase() != pin.title.toLowerCase()) ...[
                  const SizedBox(height: 2),
                  Text(
                    pin.location!,
                    style: const TextStyle(fontSize: 11, color: Colors.black45),
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _FullScreenItineraryMapPage extends StatefulWidget {
  final Map<String, dynamic> itinerary;
  final int? initialDay;

  const _FullScreenItineraryMapPage({
    required this.itinerary,
    this.initialDay,
  });

  @override
  State<_FullScreenItineraryMapPage> createState() =>
      _FullScreenItineraryMapPageState();
}

class _FullScreenItineraryMapPageState
    extends State<_FullScreenItineraryMapPage> {
  static const List<Color> _dayPalette = _ItineraryMapCardState._dayPalette;

  final MapController _mapController = MapController();
  late List<TripMapPin> _allPins;
  bool _isMapReady = false;
  int? _selectedDay;
  TripMapPin? _selectedPin;

  @override
  void initState() {
    super.initState();
    _allPins = extractItineraryMapPins(widget.itinerary);
    _selectedDay = widget.initialDay;
    final visible = _visiblePins;
    _selectedPin = visible.isNotEmpty ? visible.first : null;
  }

  List<int> get _availableDays {
    final days = _allPins
        .where((p) => p.dayNumber != null)
        .map((p) => p.dayNumber!)
        .toSet()
        .toList()
      ..sort();
    return days;
  }

  List<TripMapPin> get _visiblePins {
    if (_selectedDay == null) return _allPins;
    return _allPins
        .where((p) => p.dayNumber == _selectedDay || p.isHotel)
        .toList();
  }

  Color _colorForPin(TripMapPin pin) {
    if (pin.isHotel) return const Color(0xFFAD1457);
    if (pin.dayNumber == null) return _dayPalette.first;
    return _dayPalette[(pin.dayNumber! - 1) % _dayPalette.length];
  }

  void _fitPins(List<TripMapPin> pins) {
    if (!_isMapReady || pins.isEmpty) return;
    try {
      if (pins.length == 1) {
        _mapController.move(pins.first.point, 13.5);
        return;
      }
      final bounds = LatLngBounds.fromPoints(pins.map((p) => p.point).toList());
      final latSpan = (bounds.north - bounds.south).abs();
      final lngSpan = (bounds.east - bounds.west).abs();
      if (latSpan < 1e-5 && lngSpan < 1e-5) {
        _mapController.move(bounds.center, 14.0);
        return;
      }
      _mapController.fitCamera(
        CameraFit.bounds(
          bounds: bounds,
          padding: const EdgeInsets.all(48),
          maxZoom: 15.0,
        ),
      );
    } catch (_) {}
  }

  void _focusPin(TripMapPin pin) {
    setState(() => _selectedPin = pin);
    if (!_isMapReady) return;
    try {
      final zoom = _mapController.camera.zoom;
      _mapController.move(pin.point, zoom < 13.5 ? 14.0 : zoom);
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    final visible = _visiblePins;
    final destination = widget.itinerary['destination']?.toString().trim();
    final days = _availableDays;
    final grouped = <int, List<LatLng>>{};
    for (final pin in visible) {
      if (pin.isHotel || pin.isDestinationFallback) continue;
      grouped.putIfAbsent(pin.dayNumber ?? 1, () => []).add(pin.point);
    }
    final polylines = [
      for (final entry in grouped.entries)
        if (entry.value.length >= 2)
          Polyline(
            points: entry.value,
            strokeWidth: 3.5,
            color: _dayPalette[(entry.key - 1) % _dayPalette.length]
                .withValues(alpha: 0.75),
          ),
    ];

    final center = visible.isEmpty
        ? const LatLng(27.7172, 85.3240)
        : LatLng(
            visible.map((p) => p.point.latitude).reduce((a, b) => a + b) /
                visible.length,
            visible.map((p) => p.point.longitude).reduce((a, b) => a + b) /
                visible.length,
          );

    return Scaffold(
      appBar: AppBar(
        title: Text(
          destination != null && destination.isNotEmpty
              ? '$destination Trip Map'
              : 'Trip Map',
        ),
        backgroundColor: Colors.indigo,
        foregroundColor: Colors.white,
        actions: [
          IconButton(
            tooltip: 'Fit all locations',
            icon: const Icon(Icons.my_location),
            onPressed: () => _fitPins(visible),
          ),
        ],
      ),
      body: Column(
        children: [
          if (days.length > 1)
            SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              child: Row(
                children: [
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: ChoiceChip(
                      label: const Text('All Days'),
                      selected: _selectedDay == null,
                      onSelected: (_) {
                        setState(() {
                          _selectedDay = null;
                          _selectedPin =
                              _allPins.isNotEmpty ? _allPins.first : null;
                        });
                        WidgetsBinding.instance.addPostFrameCallback(
                          (_) => _fitPins(_visiblePins),
                        );
                      },
                    ),
                  ),
                  for (final day in days)
                    Padding(
                      padding: const EdgeInsets.only(right: 8),
                      child: ChoiceChip(
                        avatar: CircleAvatar(
                          backgroundColor:
                              _dayPalette[(day - 1) % _dayPalette.length],
                          radius: 6,
                        ),
                        label: Text('Day $day'),
                        selected: _selectedDay == day,
                        onSelected: (_) {
                          setState(() {
                            _selectedDay = day;
                            final filtered = _visiblePins;
                            _selectedPin =
                                filtered.isNotEmpty ? filtered.first : null;
                          });
                          WidgetsBinding.instance.addPostFrameCallback(
                            (_) => _fitPins(_visiblePins),
                          );
                        },
                      ),
                    ),
                ],
              ),
            ),
          Expanded(
            child: Stack(
              children: [
                FlutterMap(
                  mapController: _mapController,
                  options: MapOptions(
                    initialCenter: center,
                    initialZoom: 12.5,
                    minZoom: 3.0,
                    maxZoom: 18.0,
                    backgroundColor: const Color(0xFFE8EEF5),
                    onMapReady: () {
                      _isMapReady = true;
                      if (visible.length > 1) _fitPins(visible);
                    },
                  ),
                  children: [
                    TileLayer(
                      urlTemplate:
                          'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                      fallbackUrl:
                          'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}',
                      userAgentPackageName: 'com.smarttrip.ai',
                      maxNativeZoom: 19,
                      maxZoom: 19,
                    ),
                    if (polylines.isNotEmpty)
                      PolylineLayer(polylines: polylines),
                    MarkerLayer(
                      markers: [
                        for (final pin in visible)
                          Marker(
                            point: pin.point,
                            width: _selectedPin?.id == pin.id ? 46 : 38,
                            height: _selectedPin?.id == pin.id ? 46 : 38,
                            child: GestureDetector(
                              onTap: () => _focusPin(pin),
                              child: Container(
                                decoration: BoxDecoration(
                                  color: _colorForPin(pin),
                                  shape: BoxShape.circle,
                                  border: Border.all(
                                    color: Colors.white,
                                    width: _selectedPin?.id == pin.id ? 3 : 2,
                                  ),
                                  boxShadow: const [
                                    BoxShadow(
                                      color: Colors.black26,
                                      blurRadius: 6,
                                      offset: Offset(0, 2),
                                    ),
                                  ],
                                ),
                                alignment: Alignment.center,
                                child: pin.isHotel
                                    ? const Icon(
                                        Icons.hotel,
                                        color: Colors.white,
                                        size: 18,
                                      )
                                    : Text(
                                        '${pin.orderIndex}',
                                        style: const TextStyle(
                                          color: Colors.white,
                                          fontSize: 12,
                                          fontWeight: FontWeight.bold,
                                        ),
                                      ),
                              ),
                            ),
                          ),
                      ],
                    ),
                  ],
                ),
                Positioned(
                  left: 8,
                  bottom: 8,
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 6,
                      vertical: 2,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.white.withValues(alpha: 0.85),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: const Text(
                      '© OpenStreetMap',
                      style: TextStyle(fontSize: 10, color: Colors.black54),
                    ),
                  ),
                ),
              ],
            ),
          ),
          if (_selectedPin != null)
            SafeArea(
              top: false,
              child: Container(
                width: double.infinity,
                padding: const EdgeInsets.all(14),
                color: Colors.white,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      _selectedPin!.title,
                      style: TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.bold,
                        color: Colors.indigo.shade900,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      [
                        if (_selectedPin!.dayNumber != null)
                          'Day ${_selectedPin!.dayNumber}',
                        if (_selectedPin!.timeRange != null)
                          _selectedPin!.timeRange!,
                        if (_selectedPin!.category != null)
                          _selectedPin!.category!,
                      ].join(' · '),
                      style: const TextStyle(
                        fontSize: 12,
                        color: Colors.black54,
                      ),
                    ),
                  ],
                ),
              ),
            ),
        ],
      ),
    );
  }
}
