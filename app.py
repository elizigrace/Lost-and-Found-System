from lost_and_found import create_app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
