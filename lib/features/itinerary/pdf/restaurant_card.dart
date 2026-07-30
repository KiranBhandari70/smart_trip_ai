import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;

import '../../../core/constants/pdf_assets.dart';
import '../../../core/constants/pdf_theme.dart';
import 'footer.dart';

pw.Page buildRestaurantPage(Map<String, dynamic> itinerary) {
  final restaurants =
      itinerary["restaurants"] as List<dynamic>? ?? [];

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
            "Recommended Restaurants",
            style: PdfTheme.title(),
          ),

          pw.SizedBox(height: 25),

          if (restaurants.isEmpty)
            pw.Text(
              "No restaurant recommendations available.",
              style: PdfTheme.body(),
            )
          else
            ...restaurants.map(
                  (restaurant) => _restaurantCard(
                restaurant as Map<String, dynamic>,
              ),
            ),

          buildFooter(context),

        ],
      );
    },
  );
}

pw.Widget _restaurantCard(
    Map<String, dynamic> restaurant,
    ) {
  return pw.Container(
    margin: const pw.EdgeInsets.only(bottom: 15),
    padding: const pw.EdgeInsets.all(18),
    decoration: PdfTheme.cardDecoration(),
    child: pw.Column(
      crossAxisAlignment: pw.CrossAxisAlignment.start,
      children: [

        pw.Text(
          restaurant["restaurantName"] ??
              restaurant["name"] ??
              "Restaurant",
          style: pw.TextStyle(
            font: PdfAssets.bold,
            fontSize: 18,
          ),
        ),

        pw.SizedBox(height: 10),

        _row(
          "Cuisine",
          (restaurant["cuisines"] is List)
              ? (restaurant["cuisines"] as List).join(", ")
              : (restaurant["cuisines"]?.toString() ?? "-"),
        ),

        _row(
          "Average Cost",
          "NPR ${restaurant["averageCostForTwo"] ?? "-"}",
        ),

        _row(
          "Address",
          restaurant["address"] ??
              restaurant["localityVerbose"] ??
              "-",
        ),

        _row(
          "Rating",
          restaurant["rating"]?.toString() ??
              restaurant["aggregateRating"]?.toString() ??
              "-",
        ),
      ],
    ),
  );
}

pw.Widget _row(
    String title,
    String value,
    ) {
  return pw.Padding(
    padding: const pw.EdgeInsets.only(bottom: 8),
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