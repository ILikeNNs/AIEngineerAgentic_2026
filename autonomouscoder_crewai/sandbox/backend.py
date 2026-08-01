from typing import List, Dict, Optional, Union
import json
import os

REVIEW_CATEGORIES = ["Movies", "TV series", "Computer games", "Music albums"]

class Review:
    """
    Represents a single review.
    """
    def __init__(self, category: str, name: str, text: str, rating: float):
        """
        Initialize a Review object.

        Args:
            category (str): The category of the review.
            name (str): Name/title of the review.
            text (str): Review text.
            rating (float): Rating from 1.0 to 5.0.
        """
        if category not in REVIEW_CATEGORIES:
            raise ValueError(f"Invalid category: {category}. Must be one of {REVIEW_CATEGORIES}.")
        if not (1.0 <= rating <= 5.0):
            raise ValueError("Rating must be between 1.0 and 5.0 inclusive.")
        if round(rating * 10) != rating * 10:
            raise ValueError("Rating must be in increments of 0.1.")
        self.category = category
        self.name = name.strip()
        self.text = text.strip()
        self.rating = rating

    def to_dict(self) -> Dict[str, Union[str, float]]:
        """
        Convert the review to a dictionary for storage.

        Returns:
            Dict[str, Union[str, float]]: Review as dict.
        """
        return {
            "category": self.category,
            "name": self.name,
            "text": self.text,
            "rating": self.rating
        }

    @staticmethod
    def from_dict(data: Dict[str, Union[str, float]]) -> "Review":
        """
        Instantiate Review from dictionary.

        Args:
            data (Dict[str, Union[str, float]]): Raw dict.

        Returns:
            Review: Review instance.
        """
        category = data.get("category")
        name = data.get("name")
        text = data.get("text")
        rating = data.get("rating")
        if not isinstance(category, str) or not isinstance(name, str) or not isinstance(text, str) or not (isinstance(rating, float) or isinstance(rating, int)):
            raise ValueError("Invalid data types in review dict.")
        return Review(category, name, text, float(rating))


REVIEWS_FILE = "reviews.json"


def load_reviews() -> List[Review]:
    """
    Load all reviews from persistent storage.

    Returns:
        List[Review]: Loaded reviews.
    """
    if not os.path.exists(REVIEWS_FILE):
        return []
    try:
        with open(REVIEWS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return []
        reviews = []
        for item in data:
            try:
                review = Review.from_dict(item)
                reviews.append(review)
            except Exception:
                # skip malformed entries
                continue
        return reviews
    except (IOError, json.JSONDecodeError):
        return []


def save_review(review: Review) -> None:
    """
    Save a new review to persistent storage.

    Args:
        review (Review): Review to save.
    """
    reviews = load_reviews()
    reviews.append(review)
    try:
        with open(REVIEWS_FILE, "w", encoding="utf-8") as f:
            json.dump([r.to_dict() for r in reviews], f, indent=4)
    except IOError:
        raise IOError("Failed to write reviews to storage.")


def get_sorted_reviews(order: str = "asc") -> List[Review]:
    """
    Retrieve and sort reviews by review name.

    Args:
        order (str): 'asc' or 'desc' for sorting order.

    Returns:
        List[Review]: Sorted list of reviews.
    """
    reviews = load_reviews()
    reverse = False
    if order.lower() == "desc":
        reverse = True
    sorted_reviews = sorted(reviews, key=lambda r: r.name.lower(), reverse=reverse)
    return sorted_reviews


def get_category_average_ratings() -> Dict[str, Optional[float]]:
    """
    Calculate average ratings for each category.

    Returns:
        Dict[str, Optional[float]]: Category to average rating map.
    """
    reviews = load_reviews()
    category_totals = {category: 0.0 for category in REVIEW_CATEGORIES}
    category_counts = {category: 0 for category in REVIEW_CATEGORIES}

    for review in reviews:
        if review.category in REVIEW_CATEGORIES:
            category_totals[review.category] += review.rating
            category_counts[review.category] += 1

    averages = {}
    for category in REVIEW_CATEGORIES:
        if category_counts[category] == 0:
            averages[category] = None
        else:
            averages[category] = round(category_totals[category] / category_counts[category], 2)

    return averages
