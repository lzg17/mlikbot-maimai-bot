import io
import logging
from PIL import Image, ImageDraw, ImageFont
import os
from datetime import datetime
from scoring import (
    calculate_dx_rating,
    get_multiplier,
    normalize_score_source,
)

# --- Configuration ---
# Paths
ASSETS_DIR = os.path.join(os.path.dirname(__file__), 'assets')
TEMPLATE_PATH = os.path.join(ASSETS_DIR, 'templates', 'background.png')
FONTS_DIR = os.path.join(ASSETS_DIR, 'fonts')
RANKS_DIR = os.path.join(ASSETS_DIR, 'ranks')
UI_DIR = os.path.join(ASSETS_DIR, 'ui')
TEMPLATES_DIR = os.path.join(ASSETS_DIR, 'templates')

# Fonts
FONT_PATH = os.path.join(FONTS_DIR, 'ZenMaruGothic-Black.ttf') 

# Debug Mode (Set to True to see layout boxes)
DEBUG_LAYOUT = False

# Colors for difficulties (Header, Body)
DIFF_THEMES = {
    0: ((111, 205, 83), (59, 125, 34)),    # Basic (Green)
    1: ((246, 184, 70), (180, 110, 10)),   # Advanced (Orange)
    2: ((158, 60, 60), (94, 35, 35)),      # Expert (Red/Brown)
    3: ((109, 62, 142), (74, 42, 97)),     # Master (Purple)
    4: ((219, 172, 226), (189, 142, 196))  # Re:Master (Pink)
}

# Layout Constants for 3692x1635 Template
# Header
PFP_POS = (29, 27) 
PFP_SIZE = (256, 256)
NAME_POS = (300, 37)
RATING_POS = (286, 167)
DATE_POS = (797, 173)

# Grid Layout
# Left Side (Old - 35 scores)
OLD_START_X = 49
OLD_START_Y = 400
OLD_COLS = 7
OLD_ROWS = 5
OLD_GAP_X = 20
OLD_GAP_Y = 20
CARD_WIDTH = 335
CARD_HEIGHT = 200

# Right Side (New - 15 scores)
# Gap between grids = 100
GAP_BETWEEN_GRIDS = 94

NEW_START_X = OLD_START_X + (OLD_COLS * CARD_WIDTH) + ((OLD_COLS - 1) * OLD_GAP_X) + GAP_BETWEEN_GRIDS
NEW_START_Y = OLD_START_Y
NEW_COLS = 3
NEW_ROWS = 5
NEW_GAP_X = 20
NEW_GAP_Y = 20

MAX_IMAGE_DIMENSION = 4096


def _validate_image(image):
    if image.width > MAX_IMAGE_DIMENSION or image.height > MAX_IMAGE_DIMENSION:
        raise ValueError("Image dimensions exceed the supported limit")


def _verify_cover(path):
    try:
        with Image.open(path) as image:
            _validate_image(image)
            if image.format != "PNG":
                return False
            image.verify()
        return True
    except (Image.DecompressionBombError, OSError, ValueError):
        return False


async def get_image_from_url(url, api):
    data = await api.get_bytes(url)
    if not data:
        return None
    try:
        with Image.open(io.BytesIO(data)) as image:
            _validate_image(image)
            image.load()
            return image.convert("RGBA")
    except (Image.DecompressionBombError, OSError, ValueError) as exc:
        logging.warning("Could not decode image from %s: %s", url, exc)
        return None


async def get_cover_path(music_id, api):
    path = await api.get_cover_path(music_id)
    if path and _verify_cover(path):
        return path
    if path and os.path.exists(path):
        try:
            os.unlink(path)
        except OSError as exc:
            logging.warning("Could not remove invalid cached cover %s: %s", path, exc)
            return None

    path = await api.get_cover_path(music_id)
    if path and _verify_cover(path):
        return path
    if path and os.path.exists(path):
        try:
            os.unlink(path)
        except OSError as exc:
            logging.warning("Could not remove invalid cached cover %s: %s", path, exc)
    return None

def get_rating_plate(rating):
    # Logic to choose rank plate based on rating
    if rating < 1000: return "rank1.png"
    if rating < 2000: return "rank2.png"
    if rating < 4000: return "rank3.png"
    if rating < 7000: return "rank4.png"
    if rating < 10000: return "rank5.png"
    if rating < 12000: return "rank6.png"
    if rating < 13000: return "rank7.png"
    if rating < 14000: return "rank8.png"
    if rating < 14500: return "rank9.png"
    if rating < 15000: return "rank10.png"
    return "rank11.png"

async def draw_score_card(base_img, score_data, x, y, api, score_details=None):
    """Draws a single score card at x, y"""
    draw = ImageDraw.Draw(base_img)
    
    # Unpack data
    music_id = score_data['musicId']
    achievement = score_data['achievement']
    rating_val = score_data['rating_val']
    level_index = score_data['level']
    internal_lv = score_data['internal_lv']
    
    # Fetch song info
    song_info = api.get_song_info(music_id)
    song_title = song_info.get('name', f'Unknown ({music_id})') if song_info else f'Unknown ({music_id})'
    
    # Determine Rank
    _, rank_str = get_multiplier(achievement)
    rank_filename = rank_str.lower().replace("+", "p") + ".png"
    rank_path = os.path.join(RANKS_DIR, rank_filename)
    
    # Colors
    header_color, body_color = DIFF_THEMES.get(level_index, ((100, 100, 100), (50, 50, 50)))
    
    # Draw Card with Rounded Corners and Border
    radius = 15
    border_color = (177, 225, 255)
    border_width = 4
    
    # 1. Body (Background)
    draw.rounded_rectangle([x, y, x + CARD_WIDTH, y + CARD_HEIGHT], radius=radius, fill=body_color)
    
    # 2. Header (Top part) - Draw larger rounded rect then cover bottom to get sharp bottom corners
    draw.rounded_rectangle([x, y, x + CARD_WIDTH, y + 50 + radius], radius=radius, fill=header_color)
    draw.rectangle([x, y + 50, x + CARD_WIDTH, y + 50 + radius], fill=body_color)
    
    # Fonts
    try:
        title_font = ImageFont.truetype(FONT_PATH, 24)
        data_font = ImageFont.truetype(FONT_PATH, 25)
        rating_font = ImageFont.truetype(FONT_PATH, 32)
        small_font = ImageFont.truetype(FONT_PATH, 22)
    except OSError:
        title_font = ImageFont.load_default()
        data_font = ImageFont.load_default()
        rating_font = ImageFont.load_default()
        small_font = ImageFont.load_default()

    # --- Header Content ---
    # DX/Std Badge
    is_dx = int(music_id) >= 10000
    badge_img_name = "music_dx.png" if is_dx else "music_standard.png"
    badge_path = os.path.join(UI_DIR, badge_img_name)
    
    if os.path.exists(badge_path):
        badge_img = Image.open(badge_path).convert("RGBA")
        # Use thumbnail to preserve aspect ratio
        badge_img.thumbnail((60, 28), Image.Resampling.LANCZOS)
        base_img.paste(badge_img, (x + 8, y + 17), badge_img)
    else:
        # Fallback to text if image missing
        badge_text = "DX" if is_dx else "STD"
        badge_color = (255, 255, 255) if is_dx else (61, 163, 214)
        draw.rectangle([x + 10, y + 8, x + 70, y + 42], fill=badge_color)
        draw.text((x + 16, y + 10), badge_text, font=small_font, fill=(0,0,0))
    
    # Internal Level (Right side of header)
    # Draw a 50x40 box with body_color aligned to the right, moved down 5 and left 5
    lv_text = f"{internal_lv:.1f}"
    draw.rectangle([x + CARD_WIDTH - 55, y + 5, x + CARD_WIDTH - 5, y + 45], fill=body_color)
    
    # Center text in the box
    # Manual centering to be safe across Pillow versions
    lv_text_width = data_font.getlength(lv_text)
    draw.text((x + CARD_WIDTH - 30 - (lv_text_width / 2), y + 8), lv_text, font=data_font, fill=(255, 255, 255))

    # Song Title
    # Calculate available width: Total Width - Start X - Level Box Width - Padding
    max_title_width = CARD_WIDTH - 75 - 55 - 5
    
    display_title = song_title
    if title_font.getlength(display_title) > max_title_width:
        for i in range(len(song_title), 0, -1):
            truncated = song_title[:i] + "..."
            if title_font.getlength(truncated) <= max_title_width:
                display_title = truncated
                break
                
    draw.text((x + 75, y + 10), display_title, font=title_font, fill=(255, 255, 255))

    # --- Body Content ---
    # Cover Art (Left)
    cover_path = await get_cover_path(music_id, api)
    if cover_path:
        with Image.open(cover_path) as cover_img:
            cover_img = cover_img.convert("RGBA").resize((130, 130))
        base_img.paste(cover_img, (x + 10, y + 61), cover_img)
    else:
        # Placeholder rectangle
        draw.rectangle([x + 10, y + 75, x + 140, y + 205], outline=(255,255,255))

    # Rank Image (Center-ish)
    if os.path.exists(rank_path):
        rank_img = Image.open(rank_path).convert("RGBA")
        # Use thumbnail to preserve aspect ratio
        rank_img.thumbnail((206, 104), Image.Resampling.LANCZOS)
        # Center vertically in the space
        # Space is roughly y+30 to y+50 (20px high)
        # x is 65
        base_img.paste(rank_img, (x + 150, y + 60), rank_img)
    else:
        draw.text((x + 150, y + 60), rank_str, font=data_font, fill=(255, 255, 0))

    # Accuracy (Center)
    draw.text((x + 150, y + 120), f"{achievement:.4f}%", font=data_font, fill=(255, 255, 255))
    
    # Difficulty Label (Below Accuracy)
    level_labels = ["BASIC", "ADVANCED", "EXPERT", "MASTER", "Re:MASTER"]
    level_label = level_labels[level_index] if 0 <= level_index < len(level_labels) else "?"
    draw.text((x + 150, y + 165), level_label, font=small_font, fill=(255, 255, 255))
    
    # Rating Value (Bottom Right)
    draw.text((x + CARD_WIDTH - 53, y + 153), str(rating_val), font=rating_font, fill=(255, 255, 255))

    # FC/AP Logo
    if score_details:
        detail = score_details.get((music_id, level_index))
        if detail:
            icon_name = None
            combo_status = detail.get('comboStatus', 0)
            if combo_status == 4:
                icon_name = "music_icon_app.png"
            elif combo_status == 3:
                icon_name = "music_icon_ap.png"
            elif combo_status == 2:
                icon_name = "music_icon_fcp.png"
            elif combo_status == 1:
                icon_name = "music_icon_fc.png"
            elif detail.get('isAllPerfect'):
                icon_name = "music_icon_ap.png"
            elif detail.get('isFullCombo'):
                icon_name = "music_icon_fc.png"
            
            if icon_name:
                icon_path = os.path.join(UI_DIR, icon_name)
                if os.path.exists(icon_path):
                    icon_img = Image.open(icon_path).convert("RGBA")
                    # Resize to fit column (approx 45px width)
                    icon_img.thumbnail((120, 120), Image.Resampling.LANCZOS)
                    
                    # Position: Center of card body vertically, aligned with header box X
                    # Header box X: x + CARD_WIDTH - 55
                    # Center Y: y + 50 + (180 / 2) = y + 140
                    # Adjust for icon height
                    icon_x = x + CARD_WIDTH - 55 + (50 - icon_img.width) // 2
                    icon_y = y + 126 - (icon_img.height // 2)
                    
                    base_img.paste(icon_img, (int(icon_x), int(icon_y)), icon_img)
    
    # Border (Outside)
    draw.rounded_rectangle([x - border_width, y - border_width, x + CARD_WIDTH + border_width, y + CARD_HEIGHT + border_width], radius=radius+border_width, outline=border_color, width=border_width)

    return base_img

async def generate_top_image(username, summary, best35, best15, api, user_rating=None):
    """Generates the top plays image."""
    
    # Create lookup map for score details
    score_details = {}
    if user_rating and 'musicList' in user_rating:
        for score in user_rating['musicList']:
            mid = score.get('musicId')
            lvl = score.get('level')
            if mid is not None and lvl is not None:
                score_details[(mid, lvl)] = score
    
    # Load Template
    if not os.path.exists(TEMPLATE_PATH):
        # Create a dummy image if template missing
        base_img = Image.new('RGBA', (3692, 1635), (30, 30, 30, 255))
    else:
        base_img = Image.open(TEMPLATE_PATH).convert("RGBA")
        # Do not resize template, assume it is 3692x1635
        
    draw = ImageDraw.Draw(base_img)
    
    # --- Draw Header ---
    # Profile Picture
    aqua_user = summary.get('aquaUser') or {}
    pfp_filename = aqua_user.get('profilePicture')
    
    if pfp_filename:
        pfp_url = api.profile_picture_url(pfp_filename)
    else:
        pfp_url = api.default_profile_picture_url()

    pfp_img = await get_image_from_url(pfp_url, api)
    if pfp_img:
        pfp_img = pfp_img.resize(PFP_SIZE)
        base_img.paste(pfp_img, PFP_POS)
            
    # Name
    try:
        name_font = ImageFont.truetype(FONT_PATH, 80)
        date_font = ImageFont.truetype(FONT_PATH, 52)
    except OSError:
        name_font = ImageFont.load_default()
        date_font = ImageFont.load_default()
    
    name = summary.get('name', username)
    draw.text(NAME_POS, name, font=name_font, fill=(0, 0, 0))
    
    # Rating Plate & Value
    rating = summary.get('rating', 0)
    plate_filename = get_rating_plate(rating)
    plate_path = os.path.join(TEMPLATES_DIR, plate_filename)
    
    if os.path.exists(plate_path):
        plate_img = Image.open(plate_path).convert("RGBA")
        
        base_img.paste(plate_img, RATING_POS, plate_img)
        
        try:
            rating_val_font = ImageFont.truetype(FONT_PATH, 55)
        except OSError:
            rating_val_font = ImageFont.load_default()
            
        # Draw rating with custom spacing
        rating_str = str(rating)
        cur_x = 528
        for char in rating_str:
            draw.text((cur_x, 175), char, font=rating_val_font, fill=(255, 255, 255))
            cur_x += rating_val_font.getlength(char) + 12 # might change back to 12
    else:
        draw.text(RATING_POS, f"Rating: {rating}", font=name_font, fill=(255, 255, 0))
    
    # Date
    date_str = datetime.now().strftime("%d/%m/%Y")
    draw.text(DATE_POS, date_str, font=date_font, fill=(0, 0, 0))
    
    # --- Draw Scores ---
    
    # Helper to normalize the API payload into score entries.
    # Helper to parse and sort scores
    def parse_scores(score_list):
        parsed = []
        for item in score_list:
            if not item:
                continue

            music_id = None
            level_index = None
            achievement = None
            rating_val = None
            internal_lv = None

            try:
                if isinstance(item, dict):
                    music_id = item.get('musicId', item.get('music_id'))
                    level_index = item.get('level', item.get('levelIndex', item.get('level_index')))

                    achievement_raw = item.get('achievement', item.get('achievementRate', item.get('score')))
                    if achievement_raw is not None:
                        achievement = float(achievement_raw)
                        if achievement > 1000:
                            achievement /= 10000.0

                    rating_val = item.get('rating_val', item.get('rating'))

                    internal_lv_raw = item.get('internal_lv', item.get('internalLevel', item.get('ds', item.get('constant'))))
                    if internal_lv_raw is not None:
                        internal_lv = float(internal_lv_raw)
                elif isinstance(item, (list, tuple)):
                    if len(item) < 4:
                        continue
                    music_id = int(item[0])
                    level_index = int(item[1])
                    achievement = int(item[3]) / 10000.0
                else:
                    parts = str(item).split(':')
                    if len(parts) < 4:
                        continue

                    music_id = int(parts[0])
                    level_index = int(parts[1])
                    achievement = int(parts[3]) / 10000.0

                if music_id is not None:
                    music_id = int(music_id)
                if level_index is not None:
                    level_index = int(level_index)
            except (TypeError, ValueError, OverflowError) as exc:
                logging.warning("Skipping malformed score entry %r: %s", item, exc)
                continue

            if music_id is None or level_index is None or achievement is None:
                continue

            if internal_lv is None:
                # Get Internal Level
                song_info = api.get_song_info(music_id)
                internal_lv = 0.0
                if song_info and 'notes' in song_info:
                    notes = song_info['notes']
                    if 0 <= level_index < len(notes):
                        try:
                            internal_lv = float(notes[level_index].get('lv', 0))
                        except (TypeError, ValueError):
                            internal_lv = 0.0

            if rating_val is None:
                # Calculate Rating
                rating_val, _ = calculate_dx_rating(internal_lv, achievement)
            else:
                try:
                    rating_val = int(rating_val)
                except (TypeError, ValueError):
                    rating_val = 0

            parsed.append({
                'musicId': music_id,
                'level': level_index,
                'achievement': achievement,
                'rating_val': rating_val,
                'internal_lv': internal_lv
            })

        # Sort by rating descending
        parsed.sort(key=lambda x: x['rating_val'], reverse=True)
        return parsed

    # Parse and Sort
    normalized_best35 = normalize_score_source(best35)
    normalized_best15 = normalize_score_source(best15)

    if not normalized_best15 and user_rating:
        if isinstance(user_rating.get('best15'), (list, tuple)):
            normalized_best15 = list(user_rating['best15'])
        elif isinstance(user_rating.get('musicList'), list):
            music_list = user_rating['musicList']
            normalized_best15 = music_list[35:50] if len(music_list) >= 50 else music_list[-15:]
        elif isinstance(user_rating.get('ratingComposition'), dict):
            nested_best15 = user_rating['ratingComposition'].get('best15')
            normalized_best15 = normalize_score_source(nested_best15)

    if not normalized_best15:
        logging.warning("No best15 data was returned for %s; new-chart total will be 0.", username)

    parsed_best35 = parse_scores(normalized_best35)[:35]
    parsed_best15 = parse_scores(normalized_best15)[:15]

    # Helper to draw list
    async def draw_list(score_list, start_x, start_y, cols, rows, gap_x, gap_y):
        for i, score_data in enumerate(score_list):
            if i >= cols * rows: break
            
            # Calculate Position
            col = i % cols
            row = i // cols
            x = start_x + col * (CARD_WIDTH + gap_x)
            y = start_y + row * (CARD_HEIGHT + gap_y)
            
            await draw_score_card(base_img, score_data, x, y, api, score_details)

    # Draw Old (Best 35)
    await draw_list(parsed_best35, OLD_START_X, OLD_START_Y, OLD_COLS, OLD_ROWS, OLD_GAP_X, OLD_GAP_Y)
    
    # Draw New (Best 15)
    await draw_list(parsed_best15, NEW_START_X, NEW_START_Y, NEW_COLS, NEW_ROWS, NEW_GAP_X, NEW_GAP_Y)
    
    # --- Calculate Stats ---
    old_total = sum(x['rating_val'] for x in parsed_best35)
    new_total = sum(x['rating_val'] for x in parsed_best15)
    total_rating = old_total + new_total
    count = len(parsed_best35) + len(parsed_best15)
    average = int(total_rating / count) if count > 0 else 0
    
    stats = {
        'old_total': old_total,
        'new_total': new_total,
        'total_rating': total_rating,
        'average': average
    }
    
    # --- Debug Layout ---
    if DEBUG_LAYOUT:
        # Draw Header Boxes
        draw.rectangle([PFP_POS, (PFP_POS[0] + PFP_SIZE[0], PFP_POS[1] + PFP_SIZE[1])], outline=(255, 0, 0), width=5)
        draw.rectangle([NAME_POS, (NAME_POS[0] + 500, NAME_POS[1] + 100)], outline=(255, 0, 0), width=5) # Approx Name Box
        draw.rectangle([RATING_POS, (RATING_POS[0] + 400, RATING_POS[1] + 100)], outline=(255, 0, 0), width=5) # Approx Rating Box
        draw.rectangle([DATE_POS, (DATE_POS[0] + 300, DATE_POS[1] + 100)], outline=(255, 0, 0), width=5) # Approx Date Box
        
        # Draw Grid Areas
        old_end_x = OLD_START_X + (OLD_COLS * CARD_WIDTH) + ((OLD_COLS - 1) * OLD_GAP_X)
        old_end_y = OLD_START_Y + (OLD_ROWS * CARD_HEIGHT) + ((OLD_ROWS - 1) * OLD_GAP_Y)
        draw.rectangle([(OLD_START_X, OLD_START_Y), (old_end_x, old_end_y)], outline=(0, 255, 0), width=5)
        
        new_end_x = NEW_START_X + (NEW_COLS * CARD_WIDTH) + ((NEW_COLS - 1) * NEW_GAP_X)
        new_end_y = NEW_START_Y + (NEW_ROWS * CARD_HEIGHT) + ((NEW_ROWS - 1) * NEW_GAP_Y)
        draw.rectangle([(NEW_START_X, NEW_START_Y), (new_end_x, new_end_y)], outline=(0, 0, 255), width=5)

    # Crop image to 1560 height
    base_img = base_img.crop((0, 0, base_img.width, 1560))

    # Save to buffer
    buffer = io.BytesIO()
    base_img.save(buffer, format='PNG')
    buffer.seek(0)
    
    return buffer, stats
