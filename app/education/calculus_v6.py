"""Reviewed undergraduate introductions. SymPy cross-checks each slope independently."""

import re
from app.cognition.classroom_v6 import Page

RULES = {
    "Limits": (
        "A limit describes the value a function approaches as its input approaches a point.",
        "For the square function at x = 2, compare inputs 1.99 and 2.01. Their squares are 3.9601 and 4.0401. As the gap shrinks, both approach 4. Continuity of a polynomial lets us substitute 2 directly. This idea lets us study slopes without dividing by zero.",
        "lim (x → 2) x² = 4",
        "Nearby samples suggest a limit but cannot prove one. The two sides must agree.",
        "What happens if the left side approaches 3 and the right side approaches 5?",
        "Imagine karo tum dono taraf se 2 ke paas aa rahe ho. Input ka square dono taraf se 4 ke paas jaata hai. Isi approaching value ko limit kehte hain.",
        "Number line par 1.9 aur 2.1 mark karo. Squares 3.61 aur 4.41 hain. Ab gap ko ten times chhota karo. Dono answers 4 ke aur paas aayenge.",
    ),
    "Derivatives": (
        "A derivative measures instantaneous change in output per unit change in input.",
        "A secant connects two points. Its slope is rise divided by run. Slide the second point toward the first. When the slopes converge to a finite value from both sides, the tangent has that slope. For a position graph this gives instantaneous velocity.",
        "f′(a) = lim (h → 0) [f(a+h) − f(a)] / h",
        "A slope is a rate, not the height of the point. Their values can coincide by chance.",
        "How do the units of a position graph change when you take its derivative?",
        "Trip ki average speed aur abhi speedometer ki reading alag ho sakti hain. Position ka derivative bataata hai ki iss pal position kitni tezi se badal rahi hai.",
        "Graph par pehle do points join karo. Ab second point ko first ke kareeb lao. Line ka slope jis value par settle hota hai, wahi derivative hai.",
    ),
    "First principles": (
        "First principles means starting with the limit definition of the derivative.",
        "At x, the output is x². At x+h it is x²+2xh+h². Subtract the old output, factor h and divide by the nonzero step. Only then take the limit. This derives a rule without assuming it.",
        "[(x+h)² − x²] / h = (2xh+h²)/h = 2x+h → 2x",
        "Setting h to zero before cancellation produces 0/0, an indeterminate form.",
        "Use the same steps for f(x) = 3x². Which factor remains?",
        "Pehle naya output nikalo, phir purana minus karo. Difference ko step h se divide karo. Jab h cancel ho jaaye tab limit lo.",
        "Square ki side x se x plus h hui. Extra area mein do strips x times h aur ek corner h squared hai. Step se divide karne par 2x plus h milta hai.",
    ),
    "Standard formulas": (
        "The power rule turns a positive integer power into a coefficient and lowers the exponent by one.",
        "Constants have zero slope. A constant multiple scales the slope by the same factor. Sums can be differentiated term by term. These facts follow from linearity of the difference quotient and limit.",
        "d(xⁿ)/dx = n xⁿ⁻¹   ·   d(sin x)/dx = cos x   ·   d(eˣ)/dx = eˣ",
        "Use radians for the stated sine rule. A constant term disappears.",
        "Find the derivative of 4x³ + 2x − 9.",
        "Power ko aage laao aur exponent se ek ghatao. Constant alag se add hua hai toh uska derivative zero hoga.",
        "Ek horizontal line socho. Input badla par height nahi badli. Isi liye added constant slope mein kuch add nahi karta.",
    ),
    "Product rule": (
        "When two factors vary, each factor contributes to the change of their product.",
        "Think of a rectangle whose width and height both change. Add the two thin strips. The tiny corner contributes a higher-order term that vanishes after division by the step and taking the limit.",
        "(uv)′ = u′v + uv′",
        "Multiplying the two derivatives omits both first-order contributions.",
        "What changes if one factor is a constant?",
        "Ek baar pehle factor ko differentiate karo aur doosra same rakho. Phir roles swap karo. Dono contributions add karo.",
        "Rectangle ko thoda wider aur taller banao. Right strip aur top strip dono area badhaate hain. Sirf corner ginoge toh main change miss hoga.",
    ),
    "Quotient rule": (
        "A changing denominator affects a ratio even when its numerator stays fixed.",
        "Write y = u/v, so yv = u. Differentiate the product to obtain y′v + yv′ = u′. Isolate y′ and replace y with u/v. This works where v is nonzero and both functions are differentiable.",
        "(u/v)′ = (u′v − uv′)/v²",
        "Keep the order of subtraction. Exclude points where the original denominator is zero.",
        "What derivative do you get for 1/x at x = 2?",
        "Fraction mein denominator bhi badal raha hai. Pehle numerator ka contribution lo, phir denominator ka effect minus karo. Neeche denominator ka square aata hai.",
        "Same pizza zyada logon mein divide karoge toh share chhota hoga. Fixed numerator ke saath denominator badhne ka effect negative hai.",
    ),
    "Chain rule": (
        "A composite function passes the output of an inner function into an outer one.",
        "Use a temporary variable u for the inner expression. Find how fast the outside changes with u and multiply by how fast u changes with x. This combines two successive rates.",
        "dy/dx = (dy/du)(du/dx)",
        "Keep the inner expression inside the outer derivative. Include its rate as a multiplier.",
        "Differentiate (5x + 1)². Which factor comes from the inside?",
        "Andar ke expression ko u naam do. Bahar ka derivative u ke respect mein nikalo. Ab andar ki rate se multiply karo.",
        "Ek machine input ko triple karti hai aur agli uska square leti hai. First machine ki speed ignore karoge toh final change teen guna kam milega.",
    ),
    "Solved numericals": (
        "A numerical slope is found by differentiating first and then evaluating at the chosen input.",
        "Identify the outermost operation. Break a sum into terms, identify each power and keep its coefficient. After differentiating, substitute the requested point. A nearby secant is a useful independent estimate.",
        "f′(a) ≈ [f(a+h) − f(a−h)] / (2h)",
        "Substituting the point into the original function first loses the variable.",
        "Estimate the slope of x² at x = 3 with h = 0.1.",
        "Pehle formula se slope function banao. Ab given point put karo. Paas ke do points ki average slope se answer check kar sakte ho.",
        "Point ko pehle put kar doge toh ek fixed number bachega. Humein us point ke aas paas ka change bhi chahiye.",
    ),
    "Applications": (
        "Velocity is the time derivative of position. Acceleration is the time derivative of velocity.",
        "Suppose a cart moves along a straight track. Position in metres is the square of time in seconds, with coefficient 1 m/s². Differentiating gives velocity 2t in metres per second and acceleration 2 m/s².",
        "s(t) = t²   →   v(t) = 2t   →   a(t) = 2",
        "Velocity has a direction. Speed is its magnitude.",
        "At three seconds, how fast is the cart moving?",
        "Position se velocity milti hai aur velocity se acceleration. Har step mein time ke saath change dekhte hain.",
        "Do seconds par cart 4 metres door hai. Teen seconds par 9 metres. Average velocity 5 hai, lekin do seconds par instantaneous velocity 4 metres per second hai.",
    ),
}


def supported(s):
    return (
        s.notes == "English"
        and s.teaching in ("English", "Hinglish")
        and re.fullmatch(r"(?:maths?|mathematics|calculus)", s.subject, re.I)
        and re.fullmatch(
            r"(?:differentiation|derivatives?|differential calculus|differentiation and derivatives)",
            s.topic,
            re.I,
        )
    )


def resolve(title):
    title = title.casefold().strip(" .")
    aliases = {
        "differentiation from first principles": "First principles",
        "standard differentiation formulas": "Standard formulas",
    }
    return aliases.get(title) or next((k for k in RULES if k.casefold() == title), None)


def explain_limit(question, language):
    """Handle the distinction between a quotient at a point and its nearby values."""
    if not re.search(
        r"\b(?:divid\w*|division|denominator|bhaag)\b.{0,26}\b(?:zero|0)\b|0\s*/\s*0|zero se divide",
        question,
        re.I,
    ):
        return None
    if re.search(r"\d\s*[a-z]|\b(?:infinity|integral|matrix|complex)\b", question, re.I):
        return None
    return {
        "English": "Division asks for a unique number that reverses multiplication. Zero times any number is zero, so 0/0 has no unique answer. In a limit, 0/0 is indeterminate. For nonzero h, h/h is 1 but h²/h is h. As h approaches zero their limits are 1 and 0.",
        "Hinglish": "Zero ko kisi bhi number se multiply karo, answer zero hai. Isliye zero divided by zero ka unique answer nahi hai. Limit mein aisa form aaye toh nearby values dekho. Jab h zero nahi hai, h by h ek hai aur h squared by h sirf h hai. Jab h zero ke paas jaata hai, pehli limit ek hai aur doosri zero.",
        "Hindi": "शून्य से किसी भी संख्या को गुणा करने पर शून्य मिलता है। इसलिए शून्य बटा शून्य का कोई एक निश्चित उत्तर नहीं है। सीमा निकालते समय पास के मान देखिए। शून्य से अलग एच के लिए एच बटा एच एक है और एच वर्ग बटा एच केवल एच है। दोनों की सीमाएँ क्रमशः एक और शून्य हैं।",
    }[language]


def calculus_page(key):
    import sympy as sp

    x, h = sp.symbols("x h")
    definition, explanation, formula, mistake, check, speech, alternate = RULES[key]
    f, derivative, steps = {
        "Standard formulas": (3 * x**3 + 4, 9 * x**2, "3 × 3x² + 0 = 9x². At 2 this gives 9 × 4 = 36."),
        "Product rule": (
            x**2 * (x + 1),
            2 * x * (x + 1) + x**2,
            "u = x², v = x+1. Then u′ = 2x and v′ = 1. At 2, 4 × 3 + 4 × 1 = 16.",
        ),
        "Quotient rule": (
            x**2 / (x + 1),
            (2 * x * (x + 1) - x**2) / (x + 1) ** 2,
            "u = x², v = x+1. Exclude −1. At 2, (4 × 3 − 4 × 1) / 3² = 8/9.",
        ),
        "Chain rule": (
            (3 * x + 1) ** 2,
            6 * (3 * x + 1),
            "u = 3x+1 and y = u². Multiply 2u by 3. At 2, u = 7 so 2 × 7 × 3 = 42.",
        ),
        "Solved numericals": (
            x**3 - 2 * x,
            3 * x**2 - 2,
            "Apply the power rule to each term. 3x² − 2 becomes 3 × 4 − 2 = 10.",
        ),
    }.get(
        key, (x**2, 2 * x, "Expand (2+h)² = 4+4h+h². Subtract 4 and divide by h to get 4+h. Its limit is 4.")
    )
    fmt = lambda expr: str(expr).replace("**2", "²").replace("**3", "³").replace("*", " × ")
    slope = derivative.subs(x, 2)
    limit = sp.limit((f.subs(x, 2 + h) - f.subs(x, 2)) / h, h, 0)
    if sp.simplify(sp.diff(f, x) - derivative) != 0 or slope != limit:
        raise ValueError("Slope verification failed.")
    example = (
        f"Find the slope at x = 2 for f(x) = {fmt(f)}.\n"
        f"Method · {formula}\n{steps}\nIndependent check · the limit of the difference quotient gives {slope}."
    )
    if key == "Limits":
        example = (
            "Find the limit of (x² − 4)/(x − 2) as x approaches 2.\n"
            "Direct substitution gives 0/0. Factor the numerator as (x − 2)(x + 2). "
            "For x ≠ 2 cancel the common factor. The remaining x + 2 approaches 4 from either side."
        )
        if sp.limit((x**2 - 4) / (x - 2), x, 2) != 4:
            raise ValueError("Limit verification failed.")
    if key == "Applications":
        example = (
            "Find the instantaneous velocity at two seconds for s(t) = t² metres.\n"
            "Velocity is the derivative of position. The power rule gives v(t) = 2t. "
            "At t = 2, v = 2 × 2 = 4 m/s. The secant from 2 to 2.01 seconds gives "
            "(4.0401 − 4)/0.01 = 4.01 m/s, close to that value."
        )
    if key == "First principles":
        example = (
            "Find the slope of x² at x = 3 without the power rule.\n"
            "Compute [(3+h)² − 9]/h. Expanding gives (6h + h²)/h = 6 + h for h ≠ 0. "
            "As h approaches zero, the slope approaches 6."
        )
        if sp.limit(((3 + h) ** 2 - 9) / h, h, 0) != 6:
            raise ValueError("First principles check failed.")
    return Page(
        key,
        definition,
        explanation + "\n" + formula,
        example,
        mistake,
        check,
        speech,
        alternate,
        "SymPy calculation checked · authored explanation",
        key in ("Derivatives", "Applications"),
        "Apply the method and explain each step.",
        "Algebra, functions and coordinates",
    )
