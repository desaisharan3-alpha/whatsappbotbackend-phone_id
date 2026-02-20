"""
Seed categories into the database
"""
import uuid
from app.db.session import SessionLocal
from app.models.category import Category

def seed_categories():
    """Seed initial categories"""
    db = SessionLocal()
    try:
        # Check if categories already exist
        existing_count = db.query(Category).count()
        if existing_count > 0:
            print(f"✅ Categories already exist: {existing_count} found")
            return
        
        # Create initial categories
        categories = [
            Category(name="Web Development"),
            Category(name="App Development"),
            Category(name="Software Development"),
            Category(name="Website Design"),
            Category(name="Mobile App Development"),
            Category(name="Custom Software"),
            Category(name="E-commerce Development"),
            Category(name="SEO Services"),
            Category(name="Digital Marketing"),
            Category(name="Web Hosting")
        ]
        
        # Add categories to database
        for category in categories:
            db.add(category)
        
        db.commit()
        print(f"✅ Successfully created {len(categories)} categories:")
        
        # Display created categories
        created_categories = db.query(Category).all()
        for cat in created_categories:
            print(f"  - ID: {cat.id}, Name: {cat.name}")
            
    except Exception as e:
        print(f"❌ Error seeding categories: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_categories()
