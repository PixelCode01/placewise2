import os

from app import create_app

app = create_app()

if __name__ == '__main__':
    # The debugger allows running code from the browser, so it's opt-in.
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1', host=os.environ.get('HOST', '127.0.0.1'))
