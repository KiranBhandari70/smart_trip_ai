import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import KMeans
import numpy as np

class TravelRecommender:
    def __init__(self, attractions_data):
        self.df = pd.DataFrame(attractions_data)
        # Pre-process tags (e.g., "temple, culture" -> "temple culture")
        if not self.df.empty:
            self.df['combined_tags'] = self.df['tags'].apply(lambda x: " ".join(x) if isinstance(x, list) else str(x))

    def get_recommendations(self, user_interests):
        """
        J-2 & J-5: Using TF-IDF and Cosine Similarity (Vector Matching)
        This "learns" the relationship between user interests and attractions.
        """
        if self.df.empty: return []

        # 1. Vectorize interests and attraction tags
        vectorizer = TfidfVectorizer()
        tfidf_matrix = vectorizer.fit_transform(self.df['combined_tags'])
        
        user_vector = vectorizer.transform([" ".join(user_interests)])

        # 2. Calculate Similarity (The "AI matching" part)
        similarities = cosine_similarity(user_vector, tfidf_matrix).flatten()
        self.df['score'] = similarities

        # 3. Return top matches
        return self.df.sort_values(by='score', ascending=False).head(10).to_dict('records')

    def cluster_locations(self, n_clusters=3):
        """
        J-5: K-Means Clustering
        """
        if self.df.empty: return []
        
        # Ensure we have coordinates
        coords = self.df[['lat', 'lon']].values
        kmeans = KMeans(n_clusters=min(n_clusters, len(self.df)), random_state=42, n_init=10)
        self.df['cluster'] = kmeans.fit_predict(coords)
        
        return self.df.to_dict('records')

