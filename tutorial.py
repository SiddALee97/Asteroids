from sequence import Beat

STEPS = { 
    "game_start": [
        Beat("harry", "HARRY: Alright Barry we made it to the open space. I guess that old man wasn't crazy after all!", zoom = 3.0, key = "first_flight"),
        Beat("barry", "BARRY: Perhaps. But we'll see how long this thing holds up. He said it was more capable then modern ships if operated properly, but it seems underwhelming.", zoom = 3.0, key = "first_flight"),
        Beat("harry", "HARRY: I like it! It feels vintage and probably full of crazy stories. Lets see what we can do with it B!", zoom = 3.0, hint = "move", key = "first_flight"),
        Beat("barry", "BARRY: Alright the flight controls seem simple enough.", zoom = 3.0, hint = "cannon", key = "first_flight")
    ],
    "barry_panel": [
        Beat("barry", "BARRY: Seems simple enough. Each button has a description of what it is and the lights indicate if we have the required materials. Auto probably means that the ship will do the work for us. I wonder if I turn it off...", zoom = 2.0, key = "barry_panel"),
        Beat("harry", "HARRY: Woah this is totally retro!", zoom = 2.0, key = "harry_panel"),
        Beat("harry", "HARRY: Yo Barry whats good with these panels again man.", zoom = 2.0, key = "open_panel"),
        Beat("barry", "BARRY: ...", zoom = 2.0, key = "open_panel"),
        Beat("barry", "BARRY: If you click blinky light ship get better.", zoom = 2.0, key = "open_panel"),
        Beat("harry", "HARRY: Oh word?!", zoom = 2.0, hint = "panels", keep_open = True, key = "open_panel"),
    ],
    "harry_panel": [
        Beat("harry", "HARRY: Woah this is totally retro!", zoom = 2.0, key = "harry_panel"),
        Beat("barry", "BARRY: Seems simple enough. Each button has a description of what it is and the lights indicate if we have the required materials. Auto probably means that the ship will do the work for us. I wonder if I turn it off...", zoom = 2.0, key = "barry_panel"),
        Beat("harry", "HARRY: Yo Barry whats good with these panels again man.", zoom = 2.0, key = "open_panel"),
        Beat("barry", "BARRY: ...", zoom = 2.0, key = "open_panel"),
        Beat("barry", "BARRY: If you click blinky light ship get better.", zoom = 2.0, key = "open_panel"),
        Beat("harry", "HARRY: Oh word?!", zoom = 2.0, hint = "panels", keep_open = True, key = "open_panel"),
    ],
    "first_dash": [
        Beat("harry", "HARRY: DAMN B! Yo give me some warning before you move like that.", key = "first_dash"),
        Beat("barry", "BARRY: Sorry. I think I figured out what 'ABILITY' this ship has though...", key = "first_dash"),
    ],
    "first_grav_preview": [
        Beat("barry", "BARRY: Harry do you see that.", zoom = 1.5, key = "first_grav_preview"),
        Beat("harry", "HARRY: Yea I thought I was tripping but I think it happens everytime I hit this pedal with my foot.", zoom = 1.5, key = "first_grav_preview"),
        Beat("barry", "BARRY: Interesting. It lights up the control for dash on my end. I wonder if we time it together...", zoom = 1.5, key = "first_grav_preview"),
    ],
    "first_scrap": [
        Beat("barry", "BARRY: Scrap ore. I believe we could use those materials to upgrade the ship.", zoom = 1.5, key = "first_scrap"),
        Beat("harry", "HARRY: Oh Hell Yea! Give it a try B!", zoom = 1.5, key = "first_scrap"),
        Beat("barry", "BARRY: I guess I'll start with whatever 'ABILITY' is.", zoom = 1.5, wait_for = "ABILITY", hint = "dash", key = "first_scrap"),       
    ],
    "first_salvage": [
        Beat("barry", "BARRY: Looks like some of the salvage from that cargo drone was collected by the ship.", zoom = 1.5, key = "first_salvage"),
        Beat("harry", "HARRY: Sweet! What do I do?", zoom = 1.5, key = "first_salvage"),
        Beat("barry", "BARRY: Just click the flashing light.", zoom = 1.5, wait_for = "LASER", key = "first_salvage"),
        Beat("harry", "HARRY: Wooorrrd.", zoom = 1.5, hint = "laser", key = "first_salvage"),
    ],
    "first_hit": [
        Beat("harry", "HARRY: Barry, watch where you are flying man.", key = "first_hit"),
        Beat("barry", "BARRY: This ship is not as responsive as you would think.", key = "first_hit")
    ],
    "auto_buy": [
        Beat("barry", "BARRY: Just as I thought the ship will spend the resources we collect if we don't do it quick enough.", key = "auto_buy"),
        Beat("harry", "HARRY: That's kind of whack. Does the ship think we are stupid or something.", key = "auto_buy"),
        Beat("barry", "BARRY: I'm sure that's what that auto light indicates. It's probably a toggle.", key = "auto_buy"),
        Beat("harry", "HARRY: Oh tight!", keep_open = True, hint = "panels", key = "auto_buy"),
    ],
    "cannon_heat": [
        Beat("harry", "HARRY: Yo the cannon stopped working B!", key = "cannon_heat"),
        Beat("barry", "BARRY: It's probably overheated. I'm sure one of the tabs on your panel will show the temp.", key = "cannon_heat"),
        Beat("barry", "BARRY: If you keep your panel open you could probably control the temp better. But I guess it would be kind of hard to see.", key = "cannon_heat"),
        Beat("harry", "HARRY: Panel...tab..temp.", key = "cannon_heat"),
        Beat("harry", "HARRY: Man this ship is way more analog then i thought.", key = "cannon_heat"),
        Beat("harry", "HARRY: Rad.", key = "cannon_heat"),
    ],
    "laser": [
        Beat("harry", "HARRY: This laser is totally stripes yo!", key="laser"),
        Beat("harry", "HARRY: Now you can focus on dodgin and I can shoot wherever I want!", key="laser"),
        Beat("barry", "BARRY: Cool.", key="laser"),
    ],
    "portal_spawned": [
        Beat("barry", "BARRY: Harry I'm getting a readout is showing surge of background radiation.", key="portal_spawned"),
        Beat("harry", "HARRY: Yo what's that trippy portal looking thing over there B?", key="portal_spawned"),
        Beat("barry", "BARRY: Huh. Probably the source of this weird radiation.", key="portal_spawned"),
        Beat("harry", "HARRY: Oh we should definitely check it out!", key="portal_spawned"),
        Beat("barry", "BARRY: Hmmm.", key="portal_spawned"),
    ],
    "portal": [
        Beat("barry", "BARRY: I'm gettting another surge in radiation.", key = None),
        Beat("harry", "HARRY: Oh sick! Maybe it's another portal B.", key = None),
    ],
    "boss_contact": [
        Beat("barry", "BARRY: What is this weird worm-like creature.", zoom = 3, key = None),
        Beat("harry", "HARRY: I don't know but I like its groove.", zoom = 3, key = None),
        Beat("barry", "BARRY: Well we should probably keep an eye on it.", zoom = 3, key = None),
        Beat("barry", "BARRY: Wait something big just randomly appeared on the radar.", zoom = 3, key = None),
    ],
    "boss_resolve": [
        Beat("harry", "HARRY: I think its finally dead B!", zoom = 3, key = None),
        Beat("barry", "BARRY: Yea it's definitely dead.", zoom = 3, key = None),
        Beat("harry", "HARRY: Did the little funky guy die too?", zoom = 3, key = None),
    ],
    "boss_outro": [
        Beat("harry", "HARRY: Damn B! That was intense. I've never seen anything like that before. I can't believe we made it out in one piece.", zoom = 3, key = "boss_outro"),
        Beat("barry", "BARRY: Yea that was pretty close.", zoom = 3, key = None),
    ],
    "allyworm_executed": [
        Beat("harry", "HARRY: Damn B that felt kind of wrong.", zoom = 3, key = "allyworm_executed"),
        Beat("barry", "BARRY: We had no idea what that thing was. Better to be safe than sorry.", zoom = 3, key = "allyworm_executed"),
    ],
    "allyworm_collateral": [
        Beat(speaker="harry", text="HARRY: I don't think the little guy made it B.", zoom=3, key="allyworm_collateral"),
        Beat(speaker="barry", text="BARRY: You got to be more careful with your weapons Harry. ", zoom=3, key="allyworm_collateral"),
    ],
    "allyworm_saved": [
        Beat(speaker="barry", text="BARRY: Looks like it survived. Nice shooting Harry.", zoom=3, key="allyworm_saved"),
        Beat(speaker="harry", text="HARRY: Oh stripes! I'm glad I didn't blast the little guy.", zoom=3, key="allyworm_saved"),
        Beat(speaker="barry", text="BARRY: It looks like he wants to follow us.", zoom=3, key="allyworm_saved"),
        Beat(speaker="harry", text="HARRY: Oh word?! Can we keep him B?!", zoom=3, key="allyworm_saved"),
    ]
}

pending = []

def trigger(sequence, key, player):
    if key not in STEPS:
        return 
    if STEPS[key][0].key in sequence.seen or key in pending:
        return
    pending.append(key)