import mongoose from "mongoose";

const hotelSchema = new mongoose.Schema(
    {
        hotel_id : {
            type:String,
            required: true,
        },
        name: String,
        city: String,
        neighborhood:String,
        distance_km:Number,
        price_per_night:Number,
        rating: Number,
        review_count: Number,

        amenities: {
            type: [String],
            default: [],
            },
        available_rooms: Number,
    }
);

export default mongoose.model("Hotel", hotelSchema);