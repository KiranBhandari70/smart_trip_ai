import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../../../core/constants/pdf_assets.dart';
import '../../../core/constants/pdf_theme.dart';
import 'footer.dart';

pw.Page buildRestaurantPage(Map<String, dynamic> itinerary) {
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

pw.Widget _restaurantCard(Map<String, dynamic> restaurant) {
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
