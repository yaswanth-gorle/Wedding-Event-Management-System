import os
import sys

# Add current directory to path so we can import app
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from app import app
from wedding_v2.models import db, Inspiration

inspirations_data = [
    # Decoration
    {"category": "Decoration", "title": "Floral Aisle Entrance", "image_url": "https://images.unsplash.com/photo-1519225421980-715cb0215aed?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Decoration", "title": "Fairy Lights Canopy", "image_url": "https://images.unsplash.com/photo-1511285560929-80b456fea0bc?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Decoration", "title": "Rustic Table Setup", "image_url": "https://images.unsplash.com/photo-1478146896981-b80fe463b330?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Decoration", "title": "Lanterns & Candles", "image_url": "https://images.unsplash.com/photo-1520854221256-17451cc331bf?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Decoration", "title": "Elegant Table Setting", "image_url": "https://images.unsplash.com/photo-1515934751635-c81c6bc9a2d8?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},

    # Mandap
    {"category": "Mandap", "title": "Traditional Red & Gold", "image_url": "https://images.unsplash.com/photo-1583939003579-730e3918a45a?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Mandap", "title": "Modern Beachside", "image_url": "https://images.unsplash.com/photo-1606800052052-a08af7148866?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Mandap", "title": "Floral Dome", "image_url": "https://images.unsplash.com/photo-1561593368-233bb9cb0a88?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Mandap", "title": "Minimalist Outdoor", "image_url": "https://images.unsplash.com/photo-1505944357431-27579db47558?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},

    # Theme
    {"category": "Theme", "title": "Boho Chic", "image_url": "https://images.unsplash.com/photo-1507504031003-b417219a0fde?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Theme", "title": "Royal Heritage", "image_url": "https://images.unsplash.com/photo-1549416878-b9ca9cc218da?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Theme", "title": "Vintage Garden", "image_url": "https://images.unsplash.com/photo-1532712938310-34cb3982ef74?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Theme", "title": "Modern Night", "image_url": "https://images.unsplash.com/photo-1519741497674-611481863552?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},

    # Dress
    {"category": "Dress", "title": "Pastel Lehenga", "image_url": "https://images.unsplash.com/photo-1662998634586-778ea2ec7bef?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Dress", "title": "Classic Red Bridal", "image_url": "https://images.unsplash.com/photo-1605652579123-bc9b0e25ad36?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Dress", "title": "White Flowing Gown", "image_url": "https://images.unsplash.com/photo-1594552072238-18e4708784ea?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Dress", "title": "Elegant Sherwani", "image_url": "https://images.unsplash.com/photo-1595954445300-4b2aaca13838?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
    {"category": "Dress", "title": "Contemporary Fusion", "image_url": "https://images.unsplash.com/photo-1596450514735-111a2fe02935?ixlib=rb-4.0.3&auto=format&fit=crop&w=400&q=80"},
]

def seed():
    with app.app_context():
        # Clear existing inspiration explicitly
        Inspiration.query.delete()
        db.session.commit()
        
        for data in inspirations_data:
            item = Inspiration(**data)
            db.session.add(item)
        db.session.commit()
        print("Inspiration gallery seeded successfully with {} items!".format(len(inspirations_data)))

if __name__ == '__main__':
    seed()
