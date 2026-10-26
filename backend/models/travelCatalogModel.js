import mongoose from "mongoose";

const travelCatalogSchema = new mongoose.Schema({
  catalogType: { type: String, required: true },
  sourceId: { type: String, required: true },
  sourceOrder: { type: Number, required: true },
  data: { type: mongoose.Schema.Types.Mixed, required: true },
  syncVersion: { type: String, required: true },
  sourceUpdatedAt: { type: Date, default: Date.now },
}, { timestamps: true, minimize: false });

travelCatalogSchema.index({ catalogType: 1, sourceId: 1 }, { unique: true });
travelCatalogSchema.index({ catalogType: 1, syncVersion: 1 });

const TravelCatalog = mongoose.models.TravelCatalog || mongoose.model("TravelCatalog", travelCatalogSchema);
export default TravelCatalog;
