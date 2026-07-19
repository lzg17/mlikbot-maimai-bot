MAI2_MULTIPLIERS = [
    (100.5, 22.4, 'SSS+'),
    (100.0, 21.6, 'SSS'),
    (99.5, 21.1, 'SS+'),
    (99.0, 20.8, 'SS'),
    (98.0, 20.3, 'S+'),
    (97.0, 20.0, 'S'),
    (94.0, 16.8, 'AAA'),
    (90.0, 15.2, 'AA'),
    (80.0, 13.6, 'A'),
    (75.0, 12.0, 'BBB'),
    (70.0, 11.2, 'BB'),
    (60.0, 9.6, 'B'),
    (50.0, 8.0, 'C'),
    (0.0, 0.0, 'D')
]

# Dictionary for Rank Emojis
RANK_EMOJIS = {
    'SSS+': '<:sssp:1443130254184022059>',
    'SSS': '<:sss:1443131550282809487>',
    'SS+': '<:ssp:1443131281549426709>',
    'SS': '<:ss:1443131280584867860>',
    'S+': '<:sp:1442967914985558107>',
    'S': '<:s_:1442967916529192970>',
    'AAA': '<:aaa:1442967920685613056>',
    'AA': '<:aa:1442967922627711131>',
    'A': '<:a_:1442967913802760365>',
    'BBB': '<:bbb:1443131276566597745>',
    'BB': '<:bb:1443131277833146418>',
    'B': '<:b_webp:1443130854871400499>',
    'C': '<:c_:1443131279649542286>',
    'D': '<:d_:1443130255111094335>',
}

# Dictionary for Combo Emojis
# TODO: Replace these text placeholders with actual Discord emoji strings (e.g., '<:fc:123456789>')
COMBO_EMOJIS = {
    4: '<:app:1443126247696764978>',
    3: '<:ap:1443126249030549504>',
    2: '<:fcp:1443126250519531671>',
    1: '<:fc:1443126251333357572>'
}

def get_multiplier(achievement):
    # achievement is in percentage (e.g. 100.5)
    for cutoff, mult, rank in MAI2_MULTIPLIERS:
        if achievement >= cutoff:
            return mult, rank
    return 0.0, 'D'

def calculate_dx_rating(internal_lv, achievement):
    # achievement is percentage (e.g. 100.5)
    mult, rank = get_multiplier(achievement)
    # Formula: floor(diff * mult * (min(100.5, achievement) / 100))
    rating = int(internal_lv * mult * (min(100.5, achievement) / 100))
    return rating, rank

def get_difficulty_color(level_index):
    if level_index == 0: return 0x22ac38 # Basic (Green)
    if level_index == 1: return 0xf39800 # Advanced (Orange)
    if level_index == 2: return 0xe60012 # Expert (Red)
    if level_index == 3: return 0x9e00b9 # Master (Purple)
    if level_index == 4: return 0xffffff # Re:Master (White)
    return 0x99aab5 # Grey
