import unittest
import os
import json
from backend import Review, save_review, load_reviews, get_sorted_reviews, get_category_average_ratings, REVIEW_CATEGORIES

class TestBackend(unittest.TestCase):

    REVIEWS_FILE = "reviews.json"

    def setUp(self):
        # Remove the reviews file before each test
        if os.path.exists(self.REVIEWS_FILE):
            os.remove(self.REVIEWS_FILE)

    def tearDown(self):
        # Remove the reviews file after each test
        if os.path.exists(self.REVIEWS_FILE):
            os.remove(self.REVIEWS_FILE)

    def test_review_to_dict_and_from_dict(self):
        r = Review("Movies", "My review", "Great movie", 4.5)
        d = r.to_dict()
        r2 = Review.from_dict(d)
        self.assertEqual(r.category, r2.category)
        self.assertEqual(r.name, r2.name)
        self.assertEqual(r.text, r2.text)
        self.assertAlmostEqual(r.rating, r2.rating, places=6)

    def test_save_and_load_review(self):
        r = Review("TV series", "Series A", "Nice series", 3.0)
        save_review(r)
        reviews = load_reviews()
        self.assertTrue(any(review.name == r.name and review.category == r.category for review in reviews))

    def test_get_sorted_reviews_ascending(self):
        r1 = Review("Movies", "Alpha", "Review A", 2.0)
        r2 = Review("Music albums", "Beta", "Review B", 5.0)
        save_review(r2)
        save_review(r1)
        sorted_reviews = get_sorted_reviews(order="asc")
        names = [r.name for r in sorted_reviews]
        self.assertEqual(names, sorted(names))

    def test_get_sorted_reviews_descending(self):
        r1 = Review("Movies", "Alpha", "Review A", 2.0)
        r2 = Review("TV series", "Beta", "Review B", 5.0)
        save_review(r1)
        save_review(r2)
        sorted_reviews = get_sorted_reviews(order="desc")
        names = [r.name for r in sorted_reviews]
        self.assertEqual(names, sorted(names, reverse=True))

    def test_get_category_average_ratings_no_reviews(self):
        avgs = get_category_average_ratings()
        for cat in REVIEW_CATEGORIES:
            self.assertIsNone(avgs[cat])

    def test_get_category_average_ratings_with_reviews(self):
        save_review(Review("Movies", "M1", "Text", 4.0))
        save_review(Review("Movies", "M2", "Text", 2.0))
        save_review(Review("Music albums", "MA1", "Text", 5.0))
        avgs = get_category_average_ratings()
        self.assertEqual(avgs["Movies"], 3.0)
        self.assertEqual(avgs["Music albums"], 5.0)
        self.assertIsNone(avgs["TV series"])

    def test_rating_precision(self):
        # Valid rating
        r = Review("Computer games", "G1", "Good", 3.7)
        self.assertAlmostEqual(r.rating, 3.7, places=6)
        # Invalid rating (not 0.1 increments)
        with self.assertRaises(ValueError):
            Review("Computer games", "G2", "Bad", 3.75)
        # Invalid rating < 1.0
        with self.assertRaises(ValueError):
            Review("Computer games", "G3", "Bad", 0.9)
        # Invalid rating > 5.0
        with self.assertRaises(ValueError):
            Review("Computer games", "G4", "Bad", 5.1)

    def test_invalid_category(self):
        with self.assertRaises(ValueError):
            Review("Invalid Cat", "Name", "Text", 3.0)

if __name__ == "__main__":
    unittest.main()
