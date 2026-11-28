"""
CivicSnap AI - Seed Dataset Loader (T-12)
Populates the SQLite database with 10 realistic civic issue cases for Mysuru,
Karnataka, covering all 5 categories, varied priority levels, and statuses.
Also generates sample issue photos in the local uploads directory.
"""

import os
import json
from datetime import datetime, timedelta
from PIL import Image, ImageDraw, ImageFont
import database
import scoring

UPLOADS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")


def create_sample_image(filename: str, title: str, color: tuple) -> str:
    """
    Generates a realistic civic issue placeholder photograph for demonstration runs.
    """
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    image_path = os.path.join(UPLOADS_DIR, filename)
    if os.path.exists(image_path):
        return image_path

    # Create 600x400 image
    img = Image.new("RGB", (600, 400), color=color)
    draw = ImageDraw.Draw(img)

    # Draw border and simple graphical representation
    draw.rectangle([10, 10, 590, 390], outline=(255, 255, 255), width=3)
    draw.rectangle([20, 20, 580, 70], fill=(20, 20, 20))
    
    # Text banner
    draw.text((30, 35), "CIVICSNAP AI - FIELD REPORT CAPTURE", fill=(255, 255, 255))
    draw.text((30, 180), title, fill=(255, 255, 255))
    draw.text((30, 220), "Location: Mysuru, Karnataka", fill=(230, 230, 230))
    draw.text((30, 350), "Verification Tag: #MysuruCivicLive", fill=(200, 200, 200))

    img.save(image_path, "JPEG", quality=85)
    return image_path


SEED_CASES = [
    {
        "category": "Road Pothole",
        "area": "MG Road, Ward 112",
        "district": "Bengaluru Urban",
        "street": "MG Road Arterial Corridor, Near Trinity Circle",
        "description": "Severe arterial pothole with deep crater and active waterlogging. Poses acute accident risk and severe traffic bottleneck during peak transit hours.",
        "upvotes": 12,
        "status": "Open",
        "days_ago": 1,
        "sla_hours": 24,
        "image_file": "pothole_mg_road.jpg",
        "image_url": "https://images.unsplash.com/photo-1515162816999-a0c47dc192f7?auto=format&fit=crop&w=800&q=80",
        "image_color": (70, 75, 85),
    },
    {
        "category": "Overflowing Garbage Bin",
        "area": "Vijayanagar 2nd Stage",
        "district": "Mysuru District",
        "street": "High Tension Road Junction, Near Community Center",
        "description": "Overflowing solid waste collection point with widespread biological refuse spilling across public footpath. High disease vector risk and blocking pedestrian access.",
        "upvotes": 9,
        "status": "Open",
        "days_ago": 2,
        "sla_hours": 24,
        "image_file": "garbage_vijayanagar.jpg",
        "image_url": "https://images.unsplash.com/photo-1532996122724-e3c354a0b15b?auto=format&fit=crop&w=800&q=80",
        "image_color": (55, 105, 65),
    },
    {
        "category": "Broken Streetlight",
        "area": "Indiranagar 100ft Rd",
        "district": "Bengaluru Urban",
        "street": "100 Feet Road, Near 12th Main Metro Pier",
        "description": "Exposed high-voltage streetlight junction box with severed live wire near pedestrian crossing. Immediate lethal electrocution and acute accident risk.",
        "upvotes": 15,
        "status": "In Progress",
        "days_ago": 1,
        "sla_hours": 24,
        "image_file": "light_indiranagar.jpg",
        "image_url": "https://images.unsplash.com/photo-1542621334-a254cf47733d?auto=format&fit=crop&w=800&q=80",
        "image_color": (120, 85, 35),
    },
    {
        "category": "Blocked Drainage",
        "area": "Hebbal Ring Road",
        "district": "Bengaluru Urban",
        "street": "Outer Ring Road Expressway Service Lane",
        "description": "Blocked stormwater drain grate choked with silt and industrial debris. Massive waterlogging spreading across two vehicular lanes.",
        "upvotes": 4,
        "status": "Open",
        "days_ago": 3,
        "sla_hours": 72,
        "image_file": "drain_hebbal_ring.jpg",
        "image_url": "https://images.unsplash.com/photo-1584467541268-b040f83be3fd?auto=format&fit=crop&w=800&q=80",
        "image_color": (45, 85, 115),
    },
    {
        "category": "Open Manhole",
        "area": "Gokulam",
        "district": "Mysuru District",
        "street": "3rd Stage, 5th Cross near Temple Road",
        "description": "Hazardous open manhole on main road with no safety barricade. High accident risk for motorists and pedestrians at night.",
        "upvotes": 7,
        "status": "In Progress",
        "days_ago": 2,
        "sla_hours": 24,
        "image_file": "manhole_gokulam.jpg",
        "image_color": (180, 50, 50),
    },
    {
        "category": "Road Pothole",
        "area": "Kuvempunagar",
        "district": "Mysuru District",
        "street": "Vishwamanava Double Road, Opposite Post Office",
        "description": "Deep pothole blocking traffic on the main road. Causing sudden swerving and serious accident risk during peak hours.",
        "upvotes": 5,
        "status": "Open",
        "days_ago": 1,
        "sla_hours": 48,
        "image_file": "pothole_kuvempunagar.jpg",
        "image_color": (80, 80, 90),
    },
    {
        "category": "Blocked Drainage",
        "area": "Devaraja Mohalla",
        "district": "Mysuru District",
        "street": "Sayyaji Rao Road, Near Devraj Market Entrance",
        "description": "Severely blocked drainage causing massive waterlogging and overflowing sewage onto market footpaths.",
        "upvotes": 8,
        "status": "Open",
        "days_ago": 3,
        "sla_hours": 48,
        "image_file": "drain_devaraja.jpg",
        "image_color": (50, 90, 120),
    },
    {
        "category": "Broken Streetlight",
        "area": "Jayalakshmipuram",
        "district": "Mysuru District",
        "street": "Kalidasa Road, 2nd Main Junction",
        "description": "Streetlight pole wiring damaged and fixture broken. Entire residential street is pitch dark after 7 PM.",
        "upvotes": 2,
        "status": "Open",
        "days_ago": 4,
        "sla_hours": 72,
        "image_file": "light_jayalakshmipuram.jpg",
        "image_color": (100, 90, 40),
    },
    {
        "category": "Overflowing Garbage Bin",
        "area": "Saraswathipuram",
        "district": "Mysuru District",
        "street": "Kantharaj Urs Road, Near Swimming Pool Complex",
        "description": "Overflowing community garbage container spilling across pavement. Stray animals scattering waste onto road.",
        "upvotes": 4,
        "status": "Resolved",
        "days_ago": 5,
        "sla_hours": 48,
        "image_file": "garbage_saraswathipuram.jpg",
        "image_color": (60, 110, 60),
    },
    {
        "category": "Open Manhole",
        "area": "Mandi Mohalla",
        "district": "Mysuru District",
        "street": "Ashoka Road, Cross 4",
        "description": "Broken concrete manhole cover collapsed into chamber. Urgent accident risk near busy school zone.",
        "upvotes": 12,
        "status": "In Progress",
        "days_ago": 2,
        "sla_hours": 24,
        "image_file": "manhole_mandi.jpg",
        "image_color": (160, 40, 40),
    }
]


def seed_database(reset: bool = True) -> int:
    """
    Populates the database with realistic Mysuru seed cases.
    Returns the count of seeded records.
    """
    if reset:
        database.reset_db()
    else:
        database.init_db()

    os.makedirs(UPLOADS_DIR, exist_ok=True)
    seeded_count = 0
    now = datetime.now()

    for item in SEED_CASES:
        local_fallback = create_sample_image(
            filename=item["image_file"],
            title=f"{item['category']}: {item['area']}",
            color=item["image_color"]
        )
        # Use high-resolution verified URL if provided, with local file fallback
        image_path = item.get("image_url") or local_fallback

        score, explanation = scoring.calculate_priority(
            category=item["category"],
            description=item["description"],
            upvotes=item["upvotes"]
        )

        created_dt = now - timedelta(days=item["days_ago"], hours=item.get("days_ago", 1) * 2)
        updated_dt = created_dt + timedelta(hours=3)

        report_data = {
            "category": item["category"],
            "area": item["area"],
            "street": item["street"],
            "description": item["description"],
            "image_path": image_path,
            "upvotes": item["upvotes"],
            "priority_score": score,
            "priority_explanation": explanation,
            "status": item["status"],
            "district": item.get("district", "Mysuru District"),
            "sla_hours": item.get("sla_hours", 48),
            "created_at": created_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "updated_at": updated_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "actor_role": "SeedDataPipeline"
        }

        report_id = database.save_report(report_data)
        
        # If status is In Progress or Resolved, add audit trail entries
        if item["status"] in ("In Progress", "Resolved"):
            database.log_audit(
                report_id=report_id,
                action=f"STATUS_UPDATED: Open -> In Progress",
                actor_role="Reviewer"
            )
        if item["status"] == "Resolved":
            database.log_audit(
                report_id=report_id,
                action=f"STATUS_UPDATED: In Progress -> Resolved",
                actor_role="Reviewer"
            )

        seeded_count += 1

    print(f"Successfully seeded {seeded_count} realistic civic issue reports for Mysuru.")
    return seeded_count


if __name__ == "__main__":
    seed_database(reset=True)

