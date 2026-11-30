"""Flask web app – entry point.

Owner: Member 5

Run with:  python app.py   then open http://127.0.0.1:5000
"""

from flask import Flask

app = Flask(__name__)


@app.route("/")
def home():
    return "Movie Recommender – home page coming soon"


@app.route("/chat")
def chat():
    return "Movie Recommender – chat page coming soon"


if __name__ == "__main__":
    app.run(debug=True)
