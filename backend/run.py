import os

from app import create_app
from app.services import matcher

app = create_app()

if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        print("Warming up CareerScope matcher...")
        matcher.warm_up()
        print("CareerScope matcher is ready.")

    app.run(debug=True)
