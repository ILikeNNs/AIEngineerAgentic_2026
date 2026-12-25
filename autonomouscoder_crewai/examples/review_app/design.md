## 1. System Architecture Overview

The web application is composed of three core modules, all residing in a single flat directory:

- **`backend.py`**: Handles all processing and persistent storage of user reviews. Exposes functions for saving reviews, retrieving/sorting reviews, and calculating category averages.
- **`app.py`**: Implements the Gradio 6 user interface (UI). Binds UI actions to backend functions using explicit event configuration. Responsible for layout, user input, and data presentation.
- **`test_backend.py`**: Contains unit and integration tests for backend functions, ensuring correctness of review handling and statistical calculations.

**Data Flow:**
1. User interacts via the Gradio UI (`app.py`).
2. UI sends review creation or data query requests to backend (`backend.py`).
3. Backend reads/writes reviews to persistent storage (e.g., a local JSON or CSV file in the root directory).
4. UI displays results/query responses.
5. Test module (`test_backend.py`) validates backend behavior in isolation.

```
[User] 
   ⇅            [Gradio UI: app.py]
   ⇅          (calls backend via function bindings)
   ⇅
[Backend: backend.py] <→> [reviews.json]
   ↑               ↑
   |           [Testing: test_backend.py]
   |
[Data Persistence]
```

---

## 2. Backend Module (`backend_engineer`)
**File:** `backend.py`

### Classes & Functions

```python
# backend.py

from typing import List, Dict, Optional, Tuple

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
        pass

    def to_dict(self) -> Dict[str, str | float]:
        """
        Convert the review to a dictionary for storage.

        Returns:
            Dict[str, str | float]: Review as dict.
        """
        pass

    @staticmethod
    def from_dict(data: Dict[str, str | float]) -> "Review":
        """
        Instantiate Review from dictionary.

        Args:
            data (Dict[str, str | float]): Raw dict.

        Returns:
            Review: Review instance.
        """
        pass

def load_reviews() -> List[Review]:
    """
    Load all reviews from persistent storage.

    Returns:
        List[Review]: Loaded reviews.
    """
    pass

def save_review(review: Review) -> None:
    """
    Save a new review to persistent storage.

    Args:
        review (Review): Review to save.
    """
    pass

def get_sorted_reviews(order: str = "asc") -> List[Review]:
    """
    Retrieve and sort reviews by review name.

    Args:
        order (str): 'asc' or 'desc' for sorting order.

    Returns:
        List[Review]: Sorted list of reviews.
    """
    pass

def get_category_average_ratings() -> Dict[str, Optional[float]]:
    """
    Calculate average ratings for each category.

    Returns:
        Dict[str, Optional[float]]: Category to average rating map.
    """
    pass
```

---

## 3. Frontend Module (`frontend_engineer`)
**File:** `app.py`

### Gradio Layout & Components

```python
# app.py

import gradio as gr
from typing import Any

def submit_review(category: str, name: str, text: str, rating: float) -> str:
    """
    Handler to submit a new review.

    Args:
        category (str): Review category from dropdown.
        name (str): Review name.
        text (str): Review text.
        rating (float): Rating from 1.0 to 5.0.

    Returns:
        str: Success message.
    """
    pass

def display_reviews(order: str) -> Any:
    """
    Handler to display all saved reviews in specified order.

    Args:
        order (str): 'asc' or 'desc'.

    Returns:
        Any: Data suitable for Gradio DataFrame/Table.
    """
    pass

def show_category_averages() -> Any:
    """
    Handler to display average ratings per category.

    Returns:
        Any: Data suitable for Gradio Table/Markdown.
    """
    pass

def build_ui() -> gr.Blocks:
    """
    Assemble the Gradio interface components and layout.

    Returns:
        gr.Blocks: The root component for launching the web app.
    """
    pass

if __name__ == "__main__":
    demo = build_ui()
    demo.launch()
```

**Component/Structural Design:**
- **Category selection**: `gr.Dropdown` (`choices=REVIEW_CATEGORIES`)
- **Review name**: `gr.Textbox`
- **Review text**: `gr.Textbox`
- **Rating**: `gr.Slider` (`minimum=1.0`, `maximum=5.0`, `step=0.1`)
- **Submit button**: `gr.Button` (triggers `submit_review`)
- **Sorted review display**: `gr.Dataframe` or `gr.Table`
- **Sorting controls**: `gr.Radio` (`choices=["Ascending", "Descending"]`)
- **Average per category display**: `gr.Dataframe`, `gr.Table`, or `gr.Markdown`
- **Strictly use Gradio 6 methods for event binding, launching, and state management.**

---

## 4. Test Module (`test_engineer`)
**File:** `test_backend.py`

### Test Cases

```python
# test_backend.py

from backend import Review, save_review, load_reviews, get_sorted_reviews, get_category_average_ratings

def test_review_to_dict_and_from_dict():
    """
    Test Review serialization and deserialization.
    """
    pass

def test_save_and_load_review():
    """
    Test saving a review and loading it back from storage.
    """
    pass

def test_get_sorted_reviews_ascending():
    """
    Test sorting reviews in ascending order.
    """
    pass

def test_get_sorted_reviews_descending():
    """
    Test sorting reviews in descending order.
    """
    pass

def test_get_category_average_ratings_no_reviews():
    """
    Test average ratings per category with empty storage.
    """
    pass

def test_get_category_average_ratings_with_reviews():
    """
    Test average ratings for categories with reviews present.
    """
    pass

def test_rating_precision():
    """
    Validate that ratings allow 0.1 increments and reject out-of-bound values.
    """
    pass

def test_invalid_category():
    """
    Test storage rejects non-listed categories.
    """
    pass
```

---

**End of Design Document**