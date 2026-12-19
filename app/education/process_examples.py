"""Narrow English grounding for water-cycle errors found in local model drafts."""

import re

# Definition, mechanism, example, misconception, recall, spoken illustration.
WATER = {
    "evaporation": (
        "Liquid water becomes water vapour at a surface.",
        "Some molecules near the surface have enough energy to escape into the air. Sunlight supplies energy. Wind can carry moist air away and allow more water to evaporate.",
        "A damp shirt dries on a breezy day even though the water never boils.",
        "Boiling is unnecessary. Evaporation occurs below the boiling point too.",
        "Why might a wet towel dry faster outdoors in a breeze?",
        "Think of a wet shirt drying in the breeze. Where did the water go? It escaped from the fabric into the air as vapour.",
    ),
    "condensation": (
        "Water vapour changes into liquid water.",
        "Air that cools to its dew point becomes saturated. Vapour can condense on a cool surface or on tiny particles in the air, forming droplets.",
        "Drops collect on the outside of a cold glass as nearby air cools.",
        "Those drops came from vapour in the surrounding air. They did not pass through the glass.",
        "How would you test where the drops on a sealed cold bottle come from?",
        "Take a cold bottle out of the fridge. Even with the lid closed, drops appear outside. That's water from the air cooling into liquid.",
    ),
    "precipitation": (
        "Water falls from the atmosphere as rain, snow, sleet or hail.",
        "Droplets can collide and combine. Ice crystals can also grow. Once particles fall faster than rising air can carry them, they descend and may reach the ground.",
        "Snow falling onto a field transfers water from the atmosphere to the land.",
        "Clouds contain small droplets or ice crystals. Forming a cloud does not guarantee rain.",
        "Why can a cloud form without producing rain at the ground?",
        "Have you seen a cloudy day with no rain? The droplets can be tiny enough to stay up. When they grow large enough, they can fall.",
    ),
    "runoff": (
        "Runoff is water that flows across the land surface.",
        "When rain arrives faster than soil can absorb it, excess water can flow downhill under gravity. Paving can increase this flow.",
        "Rain on a sloping road flows into a drain and may enter a stream.",
        "Only part of the rainfall becomes surface runoff. Some enters soil or returns to the air.",
        "How would paving a garden affect runoff during the same storm?",
        "Picture rain on a sloping road. Follow one trickle downhill to the drain. That's surface runoff.",
    ),
    "infiltration": (
        "Infiltration is the entry of surface water into soil.",
        "Water moves into connected pores. The rate depends on soil structure and how wet it already is. Some water stays near roots and some travels deeper.",
        "Water poured slowly onto dry garden soil can disappear into its pores.",
        "Entering the soil does not guarantee that water reaches an aquifer. Roots can take it up first.",
        "Why might saturated soil produce more runoff during another shower?",
        "Pour a little water on loose soil. Watch it sink into small gaps. That first step into the soil is infiltration.",
    ),
    "transpiration": (
        "Transpiration is the loss of water vapour from plants.",
        "Roots absorb water. It travels up the plant, evaporates from moist surfaces inside leaves and escapes mainly through small openings called stomata.",
        "A clear bag briefly enclosing a leafy branch can collect droplets as released vapour condenses.",
        "Transpiration releases vapour. The visible liquid in the bag forms later by condensation.",
        "How does water travel from soil to the air through a plant?",
        "Imagine following water up a plant from its roots. It reaches a leaf and leaves through tiny openings as vapour.",
    ),
    "sublimation": (
        "Solid ice changes directly into water vapour.",
        "At an exposed ice surface, molecules can escape directly into dry air. This can remove snow even when the temperature stays below freezing.",
        "An uncovered ice cube in a dry freezer can gradually shrink without leaving a puddle.",
        "Sliding snow is movement. Melting makes liquid. Sublimation skips the liquid stage.",
        "Which change explains ice shrinking below freezing with no liquid present?",
        "Imagine an ice cube shrinking inside a freezer. No puddle appears. Water can go straight from ice to vapour.",
    ),
    "melting": (
        "Melting changes solid ice into liquid water.",
        "Ice absorbs energy. At the melting point, energy goes into changing the state of the water. Meltwater can flow downhill or seep into soil.",
        "A mountain stream may rise when sunshine melts snow on the slopes.",
        "Freezing reverses melting. Sublimation instead takes ice directly to vapour.",
        "Where might snowmelt go after leaving a mountain slope?",
        "Picture snow on a sunny slope. As it absorbs energy, it melts. That trickle of liquid can feed a stream.",
    ),
}
HINDI = (
    "धूप में गीली कमीज़ सुखाई है? कपड़े का पानी भाप बनकर हवा में चला जाता है। हवा नम हवा को हटाती है, इसलिए हवा चलने पर कपड़े जल्दी सूखते हैं।",
    "फ़्रिज से बंद बोतल निकालकर देखो। बाहर की बूँदें कहाँ से आईं? आसपास की हवा में मौजूद भाप ठंडी होकर पानी बन गई।",
    "कभी बादल दिखते हैं और बारिश फिर भी नहीं होती। बहुत छोटी बूँदें हवा में टिकी रह सकती हैं। बड़ी होने पर वे नीचे गिरने लगती हैं।",
    "ढलान वाली सड़क पर बारिश की एक बूँद का रास्ता सोचो। वह ज़मीन की सतह पर बहकर नाली तक पहुँच सकती है।",
    "मिट्टी में थोड़ा पानी डालो। पानी मिट्टी के छोटे खाली स्थानों में समा जाता है। कुछ पानी जड़ों के पास ही रह सकता है।",
    "पौधे की जड़ से पानी पत्ती तक पहुँचता है। फिर पत्ती के छोटे छिद्रों से भाप बनकर बाहर जाता है।",
    "बर्फ़ कभी बिना पिघले भी छोटी हो जाती है। सूखी हवा में बर्फ़ सीधे भाप बन सकती है।",
    "पहाड़ पर बर्फ़ को धूप से गर्मी मिलती है। पिघलने पर बना पानी बहकर नदी तक पहुँच सकता है।",
)
HINGLISH = (
    "सोचो, धुली हुई शर्ट हवा में जल्दी क्यों सूखती है? पानी सतह से vapour बनकर निकलता है। हवा उस नमी को हटा देती है, तो evaporation तेज़ हो सकता है।",
    "फ़्रिज से ठंडी बोतल निकालो। ढक्कन बंद है, फिर बाहर ये drops कहाँ से आईं? हवा में मौजूद water vapour ठंडी सतह पर पानी बना। इसी को condensation कहते हैं।",
    "बादल दिखते ही हमेशा बारिश होती है क्या? छोटी drops हवा में रह सकती हैं। जब वो बड़ी होकर नीचे गिरती हैं, तो ये precipitation है।",
    "बारिश में सड़क पर बहती एक बूँद को देखो। जो पानी सतह पर बहकर नाली में जाता है, वही runoff है।",
    "ज़रा सोचो, मिट्टी पर डाला हुआ पानी कहाँ गया? जो पानी मिट्टी के छोटे खाली हिस्सों में जाता है, उस प्रक्रिया को infiltration कहते हैं।",
    "पानी की एक बूँद को जड़ से पत्ती तक लेकर चलो। पत्ती के छोटे openings से वो vapour बनकर निकलती है। ये है transpiration।",
    "मान लो फ़्रीज़र में बर्फ़ का टुकड़ा छोटा हुआ, लेकिन पानी दिखा ही नहीं। जब बर्फ़ सीधे vapour बनती है, उसे sublimation कहते हैं।",
    "धूप में पहाड़ की बर्फ़ को heat मिलती है। Melting से बना पानी नीचे बहता है और किसी नदी तक पहुँच सकता है।",
)


def ground(book, topic, language, teaching="English"):
    if language == "English" and re.fullmatch(
        r"(?:introduction to )?plate tectonics", topic.strip(" .?"), re.IGNORECASE
    ):
        ground_plates(book)
        return
    if language != "English" or not re.fullmatch(
        r"(?:the )?(?:water|hydrological) cycle", topic.strip(" .?"), re.IGNORECASE
    ):
        return
    for n in book.notes:
        term = n.heading.lower().strip()
        if term in ("ice melt", "snowmelt", "ice melting", "snow melt"):
            term = "melting"
        if term in WATER:
            n.line, n.explanation, n.example, n.mistake, n.check, n.speech = WATER[term]
            if teaching in ("Hinglish", "Hindi"):
                n.speech = (HINGLISH if teaching == "Hinglish" else HINDI)[list(WATER).index(term)]
    if book.notes:
        book.worked_example = "Trace one possible path for a drop of rain that falls on a garden."
        book.solution_steps = [
            "The drop enters soil through infiltration.",
            "A root absorbs water. The plant releases vapour through transpiration.",
            "If moist air cools enough, vapour condenses into cloud droplets.",
        ]
        book.example_result = (
            "Water can return to the atmosphere through a plant. Other drops can take different paths."
        )
        book.common_mistake = (
            "Water can follow many paths. There is no single compulsory starting point or final stage."
        )
        book.flow = ["Rain", "Water enters soil", "Root uptake", "Transpiration", "Water vapour"]


def ground_plates(book):
    # USGS and Smithsonian, This Dynamic Planet. The numbers below are illustrative.
    for n in book.notes:
        term = n.heading.casefold()
        if term in {"tectonic plates", "lithospheric plates"}:
            n.line = "A tectonic plate is a moving slab of lithosphere, including crust and rigid uppermost mantle."
            n.explanation = "Plates move relative to each other over a weaker layer of mantle that can deform slowly. Pull from sinking slabs is one driver of motion."
            n.example = "The two sides of the San Andreas Fault in California slide past one another."
            n.mistake = "A plate includes more than crust. It can carry both oceanic and continental crust."
            n.speech = "Picture two large slabs sliding past each other. A tectonic plate contains crust and a rigid layer of mantle beneath it."
        if term in {"mid-ocean ridge", "mid-ocean ridges"}:
            n.line = "A mid-ocean ridge is a long submarine mountain chain where plates separate and new oceanic crust forms."
        if term == "plate boundaries":
            n.example = "Plates move apart at a spreading ridge, slide past at a transform fault and move together at a convergent boundary."
    if re.search(r"spread|ridge", book.worked_example, re.IGNORECASE):
        book.worked_example = "Illustrative example. Two markers on opposite sides of a spreading ridge move 60 cm farther apart in 20 years. Find their average separation rate."
        book.solution_steps = ["Use the change in distance between the markers.", "Divide 60 cm by 20 years."]
        book.example_result = "The full separation rate is 3 cm per year."
        book.common_mistake = "Use the change in separation across the ridge. Its length along the ocean floor measures something different."
