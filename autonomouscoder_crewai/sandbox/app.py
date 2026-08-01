import gradio as gr
from backend import REVIEW_CATEGORIES, save_review, get_sorted_reviews, get_category_average_ratings, Review
from typing import Any, List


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
    try:
        if not category or category not in REVIEW_CATEGORIES:
            return "Error: Please select a valid category."
        if not name.strip():
            return "Error: Review name cannot be empty."
        if not text.strip():
            return "Error: Review text cannot be empty."
        # Rating validation
        if rating < 1.0 or rating > 5.0 or round(rating*10) != rating*10:
            return "Error: Rating must be between 1.0 and 5.0 with increments of 0.1."

        review = Review(category, name, text, rating)
        save_review(review)
        return f"Review '{name}' saved successfully."
    except Exception as e:
        return f"Error: {str(e)}"


def display_reviews(order: str) -> List[List[Any]]:
    """
    Handler to display all saved reviews in specified order.

    Args:
        order (str): 'Ascending' or 'Descending'.

    Returns:
        List[List[Any]]: Data suitable for Gradio DataFrame/Table.
    """
    try:
        sort_order = "asc" if order.lower() == "ascending" else "desc"
        reviews = get_sorted_reviews(order=sort_order)
        table_data = [[r.category, r.name, r.text, r.rating] for r in reviews]
        return table_data
    except Exception:
        return []


def show_category_averages() -> List[List[Any]]:
    """
    Handler to display average ratings per category.

    Returns:
        List[List[Any]]: Data suitable for Gradio Table.
    """
    averages = get_category_average_ratings()
    table = []
    for category in REVIEW_CATEGORIES:
        avg = averages.get(category)
        avg_display = avg if avg is not None else "No reviews"
        table.append([category, avg_display])
    return table


def create_ui() -> gr.Blocks:
    """
    Assemble the Gradio interface components and layout.

    Returns:
        gr.Blocks: The root component for launching the web app.
    """
    with gr.Blocks(theme=gr.themes.Default()) as demo:
        gr.Markdown("# User Review Submission App")

        with gr.Row():
            category = gr.Dropdown(label="Category", choices=REVIEW_CATEGORIES, value=REVIEW_CATEGORIES[0])
            name = gr.Textbox(label="Review Name", placeholder="Enter the name/title of your review")
            rating = gr.Slider(label="Rating", minimum=1.0, maximum=5.0, step=0.1, value=3.0)

        review_text = gr.Textbox(label="Review Text", placeholder="Write your review here...", lines=4)

        submit_btn = gr.Button("Submit Review")
        submission_message = gr.Textbox(label="Submission Result", interactive=False)

        with gr.Row():
            sort_order = gr.Radio(label="Sort Reviews", choices=["Ascending", "Descending"], value="Ascending", interactive=True)
            refresh_btn = gr.Button("Refresh Reviews")

        reviews_table = gr.Dataframe(headers=["Category", "Review Name", "Review Text", "Rating"], datatype=["str", "str", "str", "number"], interactive=False)

        gr.Markdown("## Average Ratings by Category")
        average_table = gr.Dataframe(headers=["Category", "Average Rating"], interactive=False)

        # Bindings
        submit_btn.click(
            submit_review,
            inputs=[category, name, review_text, rating],
            outputs=submission_message
        )

        def update_reviews_table(order: str):
            return display_reviews(order)

        refresh_btn.click(
            update_reviews_table,
            inputs=sort_order,
            outputs=reviews_table
        )

        def update_average_table():
            return show_category_averages()

        # Initial population
        refresh_btn.click(
            update_average_table,
            inputs=None,
            outputs=average_table
        )

        # Also update average ratings on submission
        submit_btn.click(
            update_average_table,
            inputs=None,
            outputs=average_table
        )

    return demo


if __name__ == "__main__":
    demo = create_ui()
    demo.launch()
