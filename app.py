from flask import Flask, render_template, request, redirect, url_for, session, flash
from config import config
from weather_service import WeatherService
import os

app = Flask(__name__)

# Load configuration
env = os.environ.get('FLASK_ENV', 'development')
app.config.from_object(config[env])

# Initialize weather service
weather_service = WeatherService(
    api_key=app.config['OPENWEATHER_API_KEY'],
    base_url=app.config['OPENWEATHER_BASE_URL'],
    cache_timeout=app.config['CACHE_TIMEOUT']
)

# Helper functions
def get_recent_searches():
    return session.get('recent_searches', [])

def add_recent_search(city):
    recent = get_recent_searches()
    if city in recent:
        recent.remove(city)
    recent.insert(0, city)
    if len(recent) > app.config['MAX_RECENT_SEARCHES']:
        recent = recent[:app.config['MAX_RECENT_SEARCHES']]
    session['recent_searches'] = recent

def get_saved_cities():
    return session.get('saved_cities', [])

def add_saved_city(city):
    saved = get_saved_cities()
    if city not in saved:
        saved.append(city)
        session['saved_cities'] = saved
        return True
    return False

def remove_saved_city(city):
    saved = get_saved_cities()
    if city in saved:
        saved.remove(city)
        session['saved_cities'] = saved
        return True
    return False

# Routes
@app.route("/")
def home():
    recent = get_recent_searches()
    saved = get_saved_cities()
    return render_template("home.html", recent=recent, saved=saved)

@app.route("/search", methods=["POST"])
def search():
    city = request.form.get("city", "").strip()
    if not city:
        flash("Please enter a city name", "error")
        return redirect(url_for("home"))
    return redirect(url_for("weather", city=city))

@app.route("/weather/<city>")
def weather(city):
    weather_data = weather_service.get_weather(city)
    
    if weather_data.get("success"):
        add_recent_search(weather_data["city"])
    
    is_saved = weather_data.get("city") in get_saved_cities() if weather_data.get("success") else False
    
    return render_template(
        "weather.html", 
        weather=weather_data,
        is_saved=is_saved,
        icon_url=weather_service.get_weather_icon_url(weather_data.get("icon", "01d")) if weather_data.get("success") else None
    )

@app.route("/save/<city>", methods=["POST"])
def save_city(city):
    if add_saved_city(city):
        flash(f"{city} added to saved cities", "success")
    else:
        flash(f"{city} is already saved", "info")
    return redirect(url_for("weather", city=city))

@app.route("/unsave/<city>", methods=["POST"])
def unsave_city(city):
    if remove_saved_city(city):
        flash(f"{city} removed from saved cities", "success")
    else:
        flash(f"{city} was not in saved cities", "error")
    return redirect(url_for("weather", city=city))

@app.route("/saved")
def saved_cities():
    saved = get_saved_cities()
    return render_template(
        "city_list.html", 
        cities=saved, 
        title="Saved Cities",
        list_type="saved",
        empty_message="No saved cities yet. Search for a city and save it!"
    )

@app.route("/recent")
def recent_searches():
    recent = get_recent_searches()
    return render_template(
        "city_list.html", 
        cities=recent, 
        title="Recent Searches",
        list_type="recent",
        empty_message="No recent searches. Start by searching for a city!"
    )

@app.route("/clear-recent", methods=["POST"])
def clear_recent():
    session['recent_searches'] = []
    flash("Recent searches cleared", "success")
    return redirect(url_for("recent_searches"))

# Template filter
@app.template_filter('wind_direction')
def wind_direction_filter(degrees):
    directions = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE',
                  'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW']
    index = round(degrees / 22.5) % 16
    return directions[index]

if __name__ == "__main__":
    if not app.config['SECRET_KEY'] or app.config['SECRET_KEY'] == 'dev-secret-key-change-in-production':
        print("WARNING: Using default secret key!")
    app.run(debug=True, host='0.0.0.0', port=5000)