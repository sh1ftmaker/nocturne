"""Which LanternTown models NOCTURNE ships: (name, generator, upstream variant or None, parameter overrides).

Every entry is the generator's full-detail build (lod 0). Overrides only retint / relabel for the park's
gilded fairytale-carnival look.
"""

PLUM, ROYAL, ROSE, TEAL, WINE = "#3d1a63", "#26307a", "#8a2455", "#14545c", "#6e1630"

JOBS = [
    # ---------------------------------------------------------------- houses
    ("house_timber_default", "house_timber", None, {"plaster": "#e6d2cc", "timber": "#3d2a33", "accent": PLUM, "shop": True, "sign_text": "MASQUES", "goods": "hats", "emblem": "star"}),
    ("house_timber_eaves_inn", "house_timber", "eaves_inn", {"accent": WINE}),
    ("house_timber_herringbone", "house_timber", "narrow_herringbone", {"accent": ROYAL, "plaster": "#e3c3c4"}),
    ("house_stone_grand", "house_stone", "ashlar_grand", {"door_paint": PLUM}),
    ("house_stone_rose", "house_stone", "plaster_narrow", {"tint": "#c98d94", "door_paint": ROYAL}),
    ("house_stone_gable", "house_stone", "ochre_front_gable", {"door_paint": WINE}),
    ("townhouse_rose", "townhouse_narrow", "stepped_rose", {}),
    ("townhouse_blue", "townhouse_narrow", "neck_blue", {"tint": "#8e93c4"}),
    ("townhouse_mint", "townhouse_narrow", "spout_mint", {"shutter_paint": PLUM}),
    ("townhouse_cream", "townhouse_narrow", "bell_wide_cream", {"shutter_paint": ROSE}),
    # ---------------------------------------------------------------- shops
    ("shop_corner_charms", "shop_corner", None, {"sign_front": "Charms", "sign_side": "Potions", "sign_hang": "CHARMS", "paint": PLUM, "neon": "#ff4fb4", "neon2": "#ffd24a"}),
    ("shop_corner_curios", "shop_corner", "old_dark_three", {"age": 0.6, "lit": 0.65}),
    ("shop_tailor_harlequin", "shop_tailor", "carnival_stepped_tall", {}),
    ("shop_keepsakes", "shop_luggage", None, {"sign_text": "Keepsakes", "paint": WINE, "goods": "hats"}),
    ("shop_perfume", "shop_luggage", "timber_gable", {"sign_text": "Perfume", "goods": "bottles", "paint": PLUM, "trunks": 0}),
    ("shop_patisserie", "shop_luggage", "wide_three_storey", {"sign_text": "Patisserie", "goods": "cakes", "paint": ROSE, "trunks": 0, "awning": True}),
    # ---------------------------------------------------------------- larger houses
    ("tower_house_slate", "tower_house", "octagon_slate", {"trim": PLUM}),
    ("hotel_splendide", "hotel", "grand_four", {"canopy_text": "BELLEFLEUR", "tint": "#c58f9c"}),
    ("hotel_inn", "hotel", "narrow_steep", {"sign_text": "INN", "neon": "#ff4fb4"}),
    ("cafe_gallery_default", "cafe_gallery", None, {"paint": PLUM, "neon_color": "#ff4fb4"}),
    ("arcade_passage_default", "arcade_passage", None, {"passage_sign": "ARCADE", "banner_color": PLUM, "paint": TEAL}),
    ("warehouse_wharf", "warehouse", None, {"sign_text": "SIREN WHARF", "sign_sub": "BONDED STORES", "paint": TEAL}),
    # ---------------------------------------------------------------- landmarks
    ("civic_hall_ruby", "civic_hall_grand", "compact_ruby", {"moss": 0.2}),
    ("clock_tower_default", "clock_tower_hall", None, {"inscription": "NOCTURNE", "moss": 0.15, "roof": "slate", "glass_a": "#7a4fc0"}),
    ("gate_arch_grand", "gate_arch_town", "grand_slate", {"sign_text": "NOCTURNE", "poster_text": "CITY OF ENCHANTMENT", "banner_color": PLUM}),
    ("gate_arch_battlement", "gate_arch_town", "battlement", {"sign_text": "THE GILDED COURT", "poster_text": "NIGHTLY REVELS", "banner_color": WINE, "moss": 0.15}),
    ("tower_keep_royal", "tower_keep_ornate", "grand_banded", {"flag_colour": PLUM, "moss": 0.15, "pigeons": 0}),
    ("castle_fairy", "castle_far", "fairy_spires", {}),
    ("castle_royal", "castle_far", None, {"size": 1.0, "height": 30.0, "spires": 16, "turrets": 10, "bridges": 3, "soar": 1.25, "slender": 0.8, "hill": 0.0, "hill_width": 70.0, "hamlet": 0, "trees": 0, "valley_fog": 0.0, "haze": 0.1, "wall": "#f3e2ee", "masonry": "dressed", "roof": "#6a5ac0", "lit_ratio": 0.55, "glow": 16.0, "floodlit": 2.2, "seed": 27}),
    ("monument_star", "monument_star", "grand_azure", {}),
    # ---------------------------------------------------------------- plaza
    ("fountain_grand", "fountain_tiered", "quatrefoil_grand", {"moss": 0.15, "inscription": "AMOR VINCIT"}),
    ("bandstand_cupola", "bandstand", "copper_cupola", {"paint": "#f0e6dc", "trim": PLUM}),
    ("balustrade_urns", "balustrade", "terrace_urns", {}),
    ("balustrade_lanterns", "balustrade", "stair_lanterns", {}),
    ("bridge_stone", "bridge_stone", None, {}),
    ("gate_pier_lantern", "gate_pier", "grand_lantern", {}),
    ("iron_gate_grand", "iron_gate", "grand_rusticated", {}),
    ("pergola_trellis", "pergola", "painted_trellis", {}),
    # ---------------------------------------------------------------- lighting & decor
    ("lamp_globe_five", "lamp_post_globe", "five_grand", {}),
    ("lamp_gas_triple", "lamp_post_gas", "triple", {}),
    ("lamp_gas_twin", "lamp_post_gas", "twin", {}),
    ("festoon_fairground", "festoon_lights", "fairground", {}),
    ("marquee_grand", "marquee_sign", "grand_gable", {"text": "NOCTURNE", "monogram": "N", "board_color": PLUM}),
    ("banner_purple", "banner_crown", "purple_star_dagged", {}),
    ("banner_crimson", "banner_crown", "crimson_fleur", {}),
    ("wall_lantern_grand", "wall_lantern", "grand_scroll", {}),
    # ---------------------------------------------------------------- street
    ("kiosk_bell", "newspaper_kiosk", "bell_grand", {}),
    ("market_stall_bakery", "market_stall", "bakery_green", {}),
    ("street_clock", "street_clock", "station", {}),
    ("signpost_gilt", "signpost_finger", "gilt_pineapple", {}),
    ("planter_urn", "planter_urn", "flower_tazza", {}),
    # ---------------------------------------------------------------- vegetation
    ("wisteria_ancient", "vine_wisteria", "ancient_tall", {}),
    ("wisteria_pink", "vine_wisteria", "pink_small", {}),
    ("tree_weeping_pink", "tree_ornamental", "weeping_pink", {}),
    ("tree_blossom_white", "tree_ornamental", "vase_white", {}),
    ("tree_cypress", "tree_cypress", "tall_spire", {}),
]

# Built and checked, but left out to keep the download under 150 MB. Move a line into JOBS to ship it.
SPARE = [
    ("house_timber_tall_shop", "house_timber", "tall_shop", {"sign_text": "CURIOS", "goods": "bottles", "emblem": "key", "accent": ROSE}),
    ("shop_corner_copper", "shop_corner", "wide_bell_copper", {"sign_front": "Souvenirs", "sign_side": "Keepsakes", "sign_hang": "GIFTS"}),
    ("shop_tailor_rose", "shop_tailor", "rose_bell_wide", {}),
    ("shop_tailor_pastel", "shop_tailor", None, {"sign_text": "Wigs & Crowns"}),
    ("tower_house_copper", "tower_house", "copper_cap_tall", {}),
    ("cafe_gallery_grand", "cafe_gallery", "long_inn", {}),
    ("cafe_gallery_tall", "cafe_gallery", "narrow_tall", {"sign_text": "CAFE", "fascia_text_l": "ABSINTHE"}),
    ("arcade_passage_bazaar", "arcade_passage", "market_lane", {"banner_color": ROSE}),
    ("civic_hall_violet", "civic_hall_grand", None, {"roof": "slate"}),
    ("clock_tower_rose", "clock_tower_hall", "render_slate_round", {"inscription": "ANNO AMORIS", "moss": 0.15}),
    ("tower_keep_ember", "tower_keep_ornate", "slender_ember", {"moss": 0.15, "pigeons": 0}),
    ("fountain_court", "fountain_tiered", "pocket_court", {"moss": 0.15}),
    ("bandstand_grand", "bandstand", "grand_cupola", {"paint": PLUM, "date": "NOCTURNE"}),
    ("market_stall_florist", "market_stall", "florist_wide", {}),
    ("topiary_spiral", "topiary", "spiral_terracotta", {}),
]
