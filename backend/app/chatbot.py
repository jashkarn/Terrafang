"""
Context-Aware Wildlife Safety Chatbot powered by Google Gemini.
Provides species-specific survival and deterrence guidelines.
"""

import asyncio
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, field

from .config import settings


@dataclass
class ChatMessage:
    """A single chat message."""
    role: str  # "user" or "assistant"
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    species_context: Optional[str] = None


# Comprehensive wildlife safety knowledge base (used as fallback when Gemini is unavailable)
SAFETY_GUIDELINES = {
    "bear": {
        "name": "Bear",
        "danger_level": "Extremely Dangerous",
        "immediate_actions": [
            "Stay calm and do NOT run - bears can reach 35 mph",
            "Make yourself appear large by raising arms above head",
            "Speak in a firm, calm voice to identify yourself as human",
            "Back away slowly while facing the bear",
            "If attacked by a grizzly, play dead (face down, protect neck)",
            "If attacked by a black bear, fight back aggressively",
        ],
        "prevention": [
            "Store food in bear-proof containers",
            "Never leave garbage outside at night",
            "Make noise while walking in bear country",
            "Travel in groups and carry bear spray",
            "Keep a clean camp - no food smells on clothing",
        ],
        "deterrents": [
            "Bear spray (most effective within 20 feet)",
            "Air horns or loud noises",
            "Bright lights and fire",
            "Never use food as a deterrent",
        ],
    },
    "elephant": {
        "name": "Elephant",
        "danger_level": "Extremely Dangerous",
        "immediate_actions": [
            "Move to high ground or elevated structures immediately",
            "NEVER stand in an open field - elephants charge at 25 mph",
            "If in a vehicle, drive away slowly - do not rev engine",
            "Watch for warning signs: ears flared, trunk raised, loud trumpeting",
            "Find large trees or boulders to use as barriers",
            "Do not throw objects or make aggressive movements",
        ],
        "prevention": [
            "Use chili fences around crop fields (elephants hate capsaicin)",
            "Maintain buffer zones between settlements and elephant corridors",
            "Use beehive fences - elephants avoid bees",
            "Never block elephant pathways or water sources",
            "Store crops in elephant-proof structures",
        ],
        "deterrents": [
            "Chili smoke (burn chili-soaked rope)",
            "Beehive barriers",
            "Trip-wire alarms with firecrackers",
            "Flashing lights and loud sounds",
            "Fire lines (use with extreme caution)",
        ],
    },
    "tiger": {
        "name": "Tiger",
        "danger_level": "Extremely Dangerous",
        "immediate_actions": [
            "Do NOT turn your back - tigers attack from behind",
            "Maintain eye contact and face the tiger",
            "Make yourself appear large and make loud noises",
            "Back away very slowly - never run",
            "If in a group, stay together and appear unified",
            "Get inside a sturdy building or vehicle immediately",
        ],
        "prevention": [
            "Wear a face mask on the back of your head (tigers ambush from behind)",
            "Travel in groups, especially during dawn and dusk",
            "Keep livestock in secure enclosures at night",
            "Maintain bright lighting around settlement perimeters",
            "Report tiger sightings to forest department immediately",
        ],
        "deterrents": [
            "Loud noises (drums, horns, firecrackers)",
            "Bright lights and fire torches",
            "Cattle herding bells",
            "Solar-powered flashlights on perimeter",
            "Do NOT attempt physical confrontation",
        ],
    },
    "leopard": {
        "name": "Leopard",
        "danger_level": "Extremely Dangerous",
        "immediate_actions": [
            "Get indoors immediately - leopards are ambush predators",
            "Keep all children and pets inside",
            "Do NOT approach even if it appears injured",
            "Make loud noises to scare it away from a safe distance",
            "If confronted, appear large and maintain eye contact",
            "Never corner a leopard - always give it an escape route",
        ],
        "prevention": [
            "Secure livestock in strong enclosures at night",
            "Install bright perimeter lighting",
            "Remove dense bushes near homes (leopards use cover)",
            "Do not leave pet food or waste outside",
            "Avoid walking alone at dawn, dusk, or night",
        ],
        "deterrents": [
            "Strong perimeter lights (motion-activated)",
            "Loud music or radio at night",
            "Guard dogs (in groups)",
            "Secure fencing with inward-leaning tops",
            "Contact forest department for trap cages",
        ],
    },
    "wolf": {
        "name": "Wolf",
        "danger_level": "High",
        "immediate_actions": [
            "Do NOT run - maintain eye contact",
            "Make yourself appear large and aggressive",
            "Shout loudly and throw objects near (not at) the wolf",
            "Back away slowly toward safety",
            "If in a group, stay together and be loud",
            "Pick up small children immediately",
        ],
        "prevention": [
            "Keep livestock in secure pens at night",
            "Use guard animals (dogs, donkeys, llamas)",
            "Install fladry (flags on fencing) around livestock areas",
            "Remove attractants like carcasses and garbage",
            "Supervise children outdoors in wolf areas",
        ],
        "deterrents": [
            "Guard dogs (large breeds)",
            "Fladry barriers",
            "Motion-activated lights and alarms",
            "Rubber bullets (forest department only)",
            "Loud noisemakers",
        ],
    },
    "wild boar": {
        "name": "Wild Boar",
        "danger_level": "High",
        "immediate_actions": [
            "Climb to an elevated position immediately (tree, vehicle, wall)",
            "Do NOT corner or block the boar's escape path",
            "A charging boar can cause serious injury with its tusks",
            "If you cannot climb, get behind a large tree",
            "Stay still and quiet if the boar hasn't noticed you",
            "Do NOT approach piglets - mother will be nearby and aggressive",
        ],
        "prevention": [
            "Install sturdy fencing around crops (at least 4 feet high)",
            "Use underground mesh to prevent digging under fences",
            "Remove fallen fruit and food waste",
            "Use motion-sensor lights around fields",
            "Harvest crops promptly when ripe",
        ],
        "deterrents": [
            "Strong solar fencing",
            "Loud firecrackers",
            "Chili-coated fencing",
            "Guard dogs",
            "Motion-activated sprinklers",
        ],
    },
    "snake": {
        "name": "Snake",
        "danger_level": "High",
        "immediate_actions": [
            "FREEZE and identify the snake's position",
            "Back away slowly - most snakes won't chase",
            "Do NOT try to kill or catch the snake",
            "Keep a minimum distance of 6 feet",
            "If bitten: stay calm, immobilize the limb, rush to hospital",
            "Do NOT apply tourniquet, cut wound, or suck venom",
        ],
        "prevention": [
            "Keep surroundings clean - remove debris and woodpiles",
            "Seal gaps under doors and around pipes",
            "Use boots and carry a torch when walking at night",
            "Keep grass trimmed short around homes",
            "Store firewood away from the house",
        ],
        "deterrents": [
            "Naphthalene balls around perimeter",
            "Vibration (stomping while walking)",
            "Clear vegetation around homes",
            "Snake-proof mesh on windows and vents",
            "Call snake rescue - do NOT handle",
        ],
    },
    "crocodile": {
        "name": "Crocodile",
        "danger_level": "Extremely Dangerous",
        "immediate_actions": [
            "Stay at least 15 meters away from water edges",
            "RUN in a straight line away from the crocodile (zigzag is a myth)",
            "If grabbed, fight aggressively - go for eyes and nostrils",
            "Never swim in unmarked or unfamiliar water bodies",
            "Do not clean clothes or fetch water from river banks alone",
            "Crocodiles can lunge 3+ meters from water",
        ],
        "prevention": [
            "Install fencing along riverbanks near settlements",
            "Use designated, protected water access points",
            "Never wade in murky or crocodile-prone waters",
            "Keep children away from water edges",
            "Watch for slide marks on banks indicating croc presence",
        ],
        "deterrents": [
            "Stay away from water - best deterrent",
            "Noise and vibrations near water edge",
            "Elevated platforms for water access",
            "Bright lights at water access points",
            "Report sightings to wildlife department immediately",
        ],
    },
    "monkey": {
        "name": "Monkey",
        "danger_level": "Medium",
        "immediate_actions": [
            "Do NOT make eye contact - they see it as a challenge",
            "Do not show teeth (smiling = aggression to monkeys)",
            "Hide food and plastic bags immediately",
            "Do not feed or try to pet them",
            "If aggressive, back away slowly without eye contact",
            "Keep windows and doors closed",
        ],
        "prevention": [
            "Secure all food in closed containers",
            "Use monkey-proof latches on windows",
            "Do not leave clothes or shiny objects outside",
            "Install mesh screens on all openings",
            "Avoid carrying visible food or plastic bags",
        ],
        "deterrents": [
            "Water spray (garden hose)",
            "Langur urine (natural monkey deterrent)",
            "Rubber snakes placed visibly",
            "Loud sounds (clapping, air horn)",
            "Do NOT throw food to distract - this encourages return",
        ],
    },
}

# Default response for unknown species
DEFAULT_GUIDELINES = {
    "name": "Unknown Wildlife",
    "danger_level": "Variable",
    "immediate_actions": [
        "Stay calm and do not approach the animal",
        "Move to a secure indoor location",
        "Alert neighbors and local authorities",
        "Do not attempt to feed or provoke",
        "Keep children and pets indoors",
        "Contact forest department helpline",
    ],
    "prevention": [
        "Maintain awareness of surroundings",
        "Keep perimeter lighting operational",
        "Report all wildlife sightings to authorities",
        "Keep a safe distance from any wild animal",
    ],
    "deterrents": [
        "Loud noises from a safe distance",
        "Bright lights",
        "Stay behind barriers",
        "Contact wildlife rescue",
    ],
}


class WildlifeChatbot:
    """
    AI-powered chatbot providing species-specific safety guidelines.
    Uses Google Gemini for intelligent responses, with local knowledge base as fallback.
    """

    def __init__(self):
        self._model = None
        self._enabled = False
        self._chat_histories: dict = {}  # session_id -> list of messages
        self._init_gemini()

    def _init_gemini(self):
        """Initialize Google Gemini model."""
        if settings.GEMINI_API_KEY:
            try:
                import google.generativeai as genai
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self._model = genai.GenerativeModel("gemini-pro")
                self._enabled = True
                print("[CHATBOT] Gemini model initialized successfully")
            except Exception as e:
                print(f"[CHATBOT] Failed to initialize Gemini: {e}")
                self._enabled = False
        else:
            print("[CHATBOT] Gemini API key not configured - using local knowledge base")
            self._enabled = False

    def _get_system_prompt(self, species_context: Optional[str] = None) -> str:
        """Generate system prompt for Gemini."""
        base_prompt = """You are an expert wildlife safety advisor for the AI-Powered Wild Animal Detection System. 
Your role is to provide immediate, life-saving safety guidelines to rural communities facing human-wildlife conflicts.

IMPORTANT RULES:
1. Always prioritize human safety above all else.
2. Provide clear, actionable steps that anyone can follow.
3. Use simple language - your audience may not be highly educated.
4. Be specific about distances, timing, and actions.
5. Never suggest harming or killing animals - focus on deterrence and avoidance.
6. Always recommend contacting forest/wildlife authorities.
7. If unsure, err on the side of caution with stronger safety measures.
8. Respond concisely but thoroughly - lives may depend on your advice.

You have expertise in:
- Animal behavior patterns and warning signs
- Species-specific safety protocols
- Non-lethal deterrence methods
- Emergency first aid for animal attacks
- Preventive measures for human-wildlife conflict
"""
        if species_context:
            base_prompt += f"\n\nCURRENT CONTEXT: A {species_context} has been detected in the vicinity. Prioritize advice for this species."

        return base_prompt

    def _format_local_response(self, species: str) -> str:
        """Format a response from the local knowledge base."""
        guidelines = SAFETY_GUIDELINES.get(species, DEFAULT_GUIDELINES)

        response = f"🐾 **{guidelines['name']} - Safety Guidelines**\n"
        response += f"⚡ Danger Level: {guidelines['danger_level']}\n\n"

        response += "🚨 **IMMEDIATE ACTIONS:**\n"
        for i, action in enumerate(guidelines['immediate_actions'], 1):
            response += f"  {i}. {action}\n"

        response += "\n🛡️ **PREVENTION MEASURES:**\n"
        for i, measure in enumerate(guidelines['prevention'], 1):
            response += f"  {i}. {measure}\n"

        response += "\n🔊 **DETERRENT METHODS:**\n"
        for i, method in enumerate(guidelines['deterrents'], 1):
            response += f"  {i}. {method}\n"

        response += "\n📞 **EMERGENCY:** Contact Forest Department & Dial emergency services immediately if there is imminent danger."

        return response

    async def get_response(
        self,
        user_message: str,
        session_id: str = "default",
        species_context: Optional[str] = None,
    ) -> str:
        """
        Get chatbot response for a user message.
        Uses Gemini if available, falls back to local knowledge base.
        """
        # Store message in history
        if session_id not in self._chat_histories:
            self._chat_histories[session_id] = []

        self._chat_histories[session_id].append(
            ChatMessage(role="user", content=user_message, species_context=species_context)
        )

        # Check for direct species query
        lower_msg = user_message.lower().strip()
        if lower_msg in ("help", "guidelines", "safety"):
            if species_context:
                response = self._format_local_response(species_context)
            else:
                response = self._get_general_help()
        elif any(species in lower_msg for species in SAFETY_GUIDELINES.keys()):
            # Extract species from message
            for species in SAFETY_GUIDELINES.keys():
                if species in lower_msg:
                    response = self._format_local_response(species)
                    break
        elif self._enabled:
            # Use Gemini for intelligent response
            response = await self._gemini_response(user_message, session_id, species_context)
        else:
            # Fallback to local knowledge base
            if species_context and species_context in SAFETY_GUIDELINES:
                response = self._format_local_response(species_context)
            else:
                response = self._get_contextual_response(user_message)

        # Store response in history
        self._chat_histories[session_id].append(
            ChatMessage(role="assistant", content=response)
        )

        return response

    async def _gemini_response(
        self,
        user_message: str,
        session_id: str,
        species_context: Optional[str] = None,
    ) -> str:
        """Get response from Google Gemini."""
        try:
            system_prompt = self._get_system_prompt(species_context)

            # Build conversation history for context
            history_text = ""
            recent_history = self._chat_histories.get(session_id, [])[-6:]  # Last 6 messages
            for msg in recent_history[:-1]:  # Exclude current message
                history_text += f"{msg.role}: {msg.content}\n"

            full_prompt = f"{system_prompt}\n\nConversation History:\n{history_text}\n\nUser: {user_message}\n\nAssistant:"

            response = await asyncio.to_thread(
                self._model.generate_content, full_prompt
            )

            if response and response.text:
                return response.text
            else:
                return self._format_local_response(species_context or "unknown")

        except Exception as e:
            print(f"[CHATBOT] Gemini error: {e}")
            # Fallback to local knowledge
            if species_context:
                return self._format_local_response(species_context)
            return self._get_contextual_response(user_message)

    def _get_general_help(self) -> str:
        """Return general help message."""
        return """🌿 **Wildlife Safety Assistant**

I can help you with:

1. 🐾 **Species-specific safety** - Ask about any animal (e.g., "What to do if I see a leopard?")
2. 🚨 **Emergency actions** - Immediate steps when wildlife is detected
3. 🛡️ **Prevention tips** - How to keep animals away from your area
4. 🔊 **Deterrent methods** - Safe ways to scare animals away
5. 🏥 **First aid** - What to do if someone is injured

**Supported Species:** Bear, Elephant, Tiger, Leopard, Lion, Wolf, Wild Boar, Snake, Crocodile, Monkey, Hyena, Rhino, Buffalo

Simply type the animal name or ask your question!

📞 **Emergency:** Always call forest department and emergency services for immediate threats."""

    def _get_contextual_response(self, message: str) -> str:
        """Generate contextual response from keywords in the message."""
        lower = message.lower()

        if any(word in lower for word in ["attack", "bitten", "bite", "hurt", "injured"]):
            return """🏥 **EMERGENCY FIRST AID:**

1. Move the victim to safety IMMEDIATELY
2. Call emergency services (ambulance)
3. Apply pressure to bleeding wounds with clean cloth
4. Do NOT try to suck venom from snake bites
5. Keep the victim calm and still
6. Note the animal's appearance for medical team
7. Do NOT remove embedded objects
8. Keep bitten limb below heart level

📞 Call emergency services NOW: 112 / 108 (Ambulance)
📞 Forest Department emergency helpline

⚠️ Get professional medical help immediately - do not wait."""

        elif any(word in lower for word in ["prevent", "stop", "keep away", "protect", "fence"]):
            return """🛡️ **GENERAL PREVENTION MEASURES:**

1. **Fencing:** Install strong perimeter fencing (solar/electric where permitted)
2. **Lighting:** Motion-activated bright lights around boundaries
3. **Cleanliness:** Remove food waste, fallen fruit, and attractants
4. **Vegetation:** Clear bushes and tall grass near homes
5. **Storage:** Keep food and crops in secure structures
6. **Awareness:** Know which animals are common in your area
7. **Community:** Set up a neighborhood alert system
8. **Reporting:** Report all sightings to forest department

🌙 **Night Safety:**
- Avoid walking alone after dark
- Carry a bright torch
- Make noise while walking
- Stay in groups"""

        elif any(word in lower for word in ["child", "children", "kids", "school"]):
            return """👧 **CHILD SAFETY AROUND WILDLIFE:**

1. Never let children walk to school alone in wildlife areas
2. Teach children to recognize warning signs of animal presence
3. Establish safe routes with cleared vegetation
4. Schools should have enclosed compounds
5. Keep children indoors during dawn and dusk
6. Teach "STOP, DON'T RUN, LOOK BIG" rule
7. Children should never approach or feed wild animals
8. Install alarms along school routes

📢 **Teach children:**
- To run TOWARD buildings, not into open areas
- To make loud noises in groups
- To tell adults immediately about any animal sighting"""

        else:
            return self._get_general_help()

    def get_chat_history(self, session_id: str = "default") -> list:
        """Get chat history for a session."""
        return self._chat_histories.get(session_id, [])

    def clear_history(self, session_id: str = "default"):
        """Clear chat history for a session."""
        if session_id in self._chat_histories:
            self._chat_histories[session_id] = []

    @property
    def is_ai_enabled(self) -> bool:
        """Check if Gemini AI is available."""
        return self._enabled


# Singleton instance
chatbot = WildlifeChatbot()
