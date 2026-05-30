from app.database.session import get_session
from app.models.listing import Listing
import random

# Use picsum.photos for guaranteed reliable hotlinking
dummy_images = [
    f"https://picsum.photos/seed/house{i}/800/600" for i in range(1, 21)
]

with get_session() as session:
    listings = session.query(Listing).all()
    updated_count = 0
    for listing in listings:
        num_images = random.randint(4, 8)
        selected = random.sample(dummy_images, num_images)
        # Ensure we use 'url' instead of 'image'
        media_list = [{"url": url} for url in selected]
        
        listing.media = media_list
        updated_count += 1
        
    session.commit()
    print(f"Successfully replaced images with reliable Picsum links for {updated_count} listings.")
