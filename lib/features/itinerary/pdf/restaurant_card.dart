// PDF layout builder for the local food and dining recommendations page in Smart Trip AI.
// Renders up to four recommended restaurants or local dishes with cuisine, cost, and location.

import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../../../core/constants/pdf_assets.dart';
import '../../../core/constants/pdf_theme.dart';
import 'footer.dart';

// Builds the A4 PDF page listing recommended restaurants and local food specialties.
pw.Page buildRestaurantPage(Map<String, dynamic> itinerary) {
  // Read restaurant entries from saved trip fields or fall back to AI local food suggestions.
  final rawRestaurants = itinerary["restaurants"] is List &&
          (itinerary["restaurants"] as List).isNotEmpty
      ? itinerary["restaurants"] as List
      : (itinerary["aiResult"] is Map &&
              itinerary["aiResult"]["local_foods"] is List
          ? itinerary["aiResult"]["local_foods"] as List
          : const []);
  final restaurants = rawRestaurants
      .whereType<Map>()
      .map((item) => Map<String, dynamic>.from(item))
      .toList();

  return pw.Page(
    pageTheme: pw.PageTheme(
      pageFormat: PdfPageFormat.a4,
      margin: const pw.EdgeInsets.all(35),
    ),
    build: (context) {
      return pw.Column(
        crossAxisAlignment: pw.CrossAxisAlignment.start,
        children: [
          pw.Text(
            "Local Food & Dining Recommendations",
            style: PdfTheme.title(),
          ),
          pw.SizedBox(height: 20),
          // Show a fallback message if empty, otherwise render up to four dining cards.
          if (restaurants.isEmpty)
            pw.Text(
              "No local food recommendations available.",
              style: PdfTheme.body(),
            )
          else
            ...restaurants.take(4).map(_restaurantCard),
          pw.Spacer(),
          pw.Divider(),
          buildFooter(context),
        ],
      );
    },
  );
}

// Helper widget that builds a single card for a recommended restaurant or local dish.
pw.Widget _restaurantCard(Map<String, dynamic> restaurant) {
  // Normalize name, cuisine category, estimated NPR price, and location strings.
  final name = (restaurant["name"] ??
          restaurant["food_name"] ??
          restaurant["restaurantName"] ??
          "Local Specialty")
      .toString();
  final cuisine = (restaurant["cuisines"] is List)
      ? (restaurant["cuisines"] as List).join(", ")
      : (restaurant["cuisine"] ??
              restaurant["food_type"] ??
              restaurant["cuisines"] ??
              "-")
          .toString();
  final price = restaurant["priceRange"] ??
      (restaurant["estimated_cost_npr"] != null
          ? "NPR ${restaurant["estimated_cost_npr"]}"
          : (restaurant["averageCostForTwo"] != null
              ? "NPR ${restaurant["averageCostForTwo"]}"
              : "-"));
  final location = (restaurant["location"] ??
          restaurant["address"] ??
          restaurant["localityVerbose"] ??
          "-")
      .toString();
  final description = restaurant["description"]?.toString();

  // Render the bordered dining recommendation card.
  return pw.Container(
    margin: const pw.EdgeInsets.only(bottom: 12),
    padding: const pw.EdgeInsets.all(14),
    decoration: PdfTheme.cardDecoration(),
    child: pw.Column(
      crossAxisAlignment: pw.CrossAxisAlignment.start,
      children: [
        pw.Text(
          name,
          style: pw.TextStyle(
            font: PdfAssets.bold,
            fontSize: 16,
          ),
        ),
        pw.SizedBox(height: 8),
        _row("Category", cuisine),
        _row("Estimated Cost", price.toString()),
        _row("Location", location),
        if (description != null && description.isNotEmpty)
          _row("Highlights", description),
      ],
    ),
  );
}

// Helper widget that renders a single aligned label-and-value row inside a restaurant card.
pw.Widget _row(String title, String value) {
  return pw.Padding(
    padding: const pw.EdgeInsets.only(bottom: 5),
    child: pw.Row(
      crossAxisAlignment: pw.CrossAxisAlignment.start,
      children: [
        pw.SizedBox(
          width: 110,
          child: pw.Text(
            title,
            style: PdfTheme.heading(),
          ),
        ),
        pw.Expanded(
          child: pw.Text(
            value,
            style: PdfTheme.body(),
          ),
        ),
      ],
    ),
  );
}
