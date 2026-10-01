from pathlib import Path

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score


class AttractionClustering:

    def __init__(self, n_clusters=5, random_state=42):

        self.n_clusters = n_clusters
        self.random_state = random_state

        base_dir = Path(__file__).resolve().parents[2]

        self.data_path = (
            base_dir
            / "data"
            / "processed"
            / "attractions_features.csv"
        )

        self.output_path = (
            base_dir
            / "data"
            / "processed"
            / "attractions_clustered.csv"
        )

        self.data = pd.read_csv(self.data_path)

        self.feature_columns = self._get_features()

        self.scaler = StandardScaler()

        self.model = KMeans(
            n_clusters=self.n_clusters,
            random_state=self.random_state,
            n_init=20,
        )

    def _get_features(self):
        """
        Features used for geographic attraction clustering.
        """

        features = [
            "latitude",
            "longitude",
            "visit_duration_hours",
        ]

        return [
            column
            for column in features
            if column in self.data.columns
        ]

    def _prepare_features(self):
        """
        Convert clustering features to numeric values
        and handle missing values.
        """

        X = self.data[self.feature_columns].copy()

        for column in X.columns:

            X[column] = pd.to_numeric(
                X[column],
                errors="coerce",
            )

        # Replace missing values with column median.
        X = X.fillna(X.median())

        # If an entire column is NaN, replace with 0.
        X = X.fillna(0)

        return X

    def evaluate_clusters(self, min_k=3, max_k=8):
        """
        Evaluate different K values using Silhouette Score.
        """

        X = self._prepare_features()

        X_scaled = self.scaler.fit_transform(X)

        print("\n" + "=" * 40)
        print("K-MEANS CLUSTER EVALUATION")
        print("=" * 40)

        results = []

        for k in range(min_k, max_k + 1):

            model = KMeans(
                n_clusters=k,
                random_state=self.random_state,
                n_init=20,
            )

            labels = model.fit_predict(X_scaled)

            score = silhouette_score(
                X_scaled,
                labels,
            )

            results.append(
                {
                    "k": k,
                    "silhouette_score": score,
                }
            )

            print(
                f"K={k} "
                f"→ Silhouette Score: {score:.4f}"
            )

        return pd.DataFrame(results)

    def fit(self):
        """
        Train K-Means and assign clusters.
        """

        X = self._prepare_features()

        X_scaled = self.scaler.fit_transform(X)

        labels = self.model.fit_predict(X_scaled)

        # Copy first to avoid DataFrame fragmentation warning.
        self.data = self.data.copy()

        self.data["cluster"] = labels

        self.cluster_features = X

        return self

    def print_summary(self):
        """
        Print cluster statistics.
        """

        print("\n" + "=" * 40)
        print("SMARTTRIP AI - ATTRACTION CLUSTERS")
        print("=" * 40)

        for cluster_id in range(self.n_clusters):

            cluster_data = self.data[
                self.data["cluster"] == cluster_id
            ]

            if cluster_data.empty:

                print(f"\nCluster {cluster_id}")
                print("Attractions: 0")

                continue

            cluster_features = self.cluster_features.loc[
                cluster_data.index
            ]

            latitude_center = cluster_features[
                "latitude"
            ].mean()

            longitude_center = cluster_features[
                "longitude"
            ].mean()

            average_duration = cluster_features[
                "visit_duration_hours"
            ].mean()

            category_columns = [
                column
                for column in self.data.columns
                if column.startswith("category_")
            ]

            category_counts = {}

            for column in category_columns:

                count = int(
                    cluster_data[column]
                    .fillna(0)
                    .sum()
                )

                if count > 0:

                    category_name = (
                        column
                        .replace("category_", "")
                        .replace("_", " ")
                    )

                    category_counts[
                        category_name
                    ] = count

            top_categories = sorted(
                category_counts.items(),
                key=lambda x: x[1],
                reverse=True,
            )[:5]

            print(f"\nCluster {cluster_id}")
            print(
                f"Attractions: "
                f"{len(cluster_data)}"
            )

            print(
                f"Center: "
                f"{latitude_center:.4f}, "
                f"{longitude_center:.4f}"
            )

            print(
                f"Average duration: "
                f"{average_duration:.2f} hours"
            )

            print(
                f"Top categories: "
                f"{top_categories}"
            )

    def save(self):
        """
        Save clustered dataset.
        """

        self.output_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.data.to_csv(
            self.output_path,
            index=False,
        )

        print(
            f"\nSaved clustered dataset:\n"
            f"{self.output_path}"
        )


if __name__ == "__main__":

    clustering = AttractionClustering(
        n_clusters=5
    )

    # Evaluate K values from 3 to 8.
    clustering.evaluate_clusters(
        min_k=3,
        max_k=8,
    )

    # Train final model.
    clustering.fit()

    # Print cluster information.
    clustering.print_summary()

    # Save clustered dataset.
    clustering.save()