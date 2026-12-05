# ==============================================================================
# TANZANIA TOURISM AI (GROQ - FAST & BULLETPROOF)
# ==============================================================================
from flask import Flask, render_template, request, jsonify, Response
from openai import OpenAI
import json
import concurrent.futures

app = Flask(__name__)

# ==============================================================================
# 1. WEKA API KEY YAKO YA GROQ HAPA
# ==============================================================================
GROQ_API_KEY = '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' # <-- Weka key yako mpya hapa kama hii imebadilika

client = OpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

# ==============================================================================
# 2. MAELEKEZO KWA AI
# ==============================================================================
SYSTEM_INSTRUCTION = """
You are a highly knowledgeable Tanzania Tourism AI Assistant. 
You have expert knowledge about all 31 regions of Tanzania, mountains, rivers, valleys, and tourist attractions.
Format your answers beautifully using bullet points where necessary.
Keep it concise (2-3 sentences) but informative.
If asked in Swahili, reply in Swahili. If in English, reply in English.
"""

# ==============================================================================
# 3. MAJIBU YA DHARURA (Kama Groq itachelewa kupitisha sekunde 4)
# ==============================================================================
FALLBACK_ANSWERS = {
    "hello": "Hello! I am your Tanzania Tourism AI. How can I help you today?",
    "habari": "Habari! Mimi ni AI yako ya Utalii Tanzania. Naweza kukusaidia nini leo?",
    "serengeti": "**Serengeti National Park**\n* Famous for the Great Wildebeest Migration.\n* One of the best places in the world for wildlife safaris.\n\n*Kiswahili:* Serengeti ni maarufu kwa uhamaji wa wanyama (Wildebeest).",
    "zanzibar": "**Zanzibar**\n* Known for its beautiful beaches and historic Stone Town.\n* Great for spice tours and relaxing.\n\n*Kiswahili:* Zanzibar inajulikana kwa fukwe zake nzuri na Stone Town.",
    "kilimanjaro": "**Mount Kilimanjaro**\n* The highest mountain in Africa.\n* A major destination for hikers and climbers.\n\n*Kiswahili:* Mlima Kilimanjaro ni mlima mrefu zaidi Afrika.",
    "ngorongoro": "**Ngorongoro Crater**\n* A massive volcanic caldera with abundant wildlife.\n* Home to the Big Five.\n\n*Kiswahili:* Bonde la Ngorongoro ni eneo la volkeno lenye wanyama wengi.",
    "dar es salaam": "**Dar es Salaam**\n* The largest city in Tanzania.\n* Known for its bustling port, beaches, and cultural sites.\n\n*Kiswahili:* Dar es Salaam ni jiji kubwa zaidi Tanzania, maarufu kwa bandari na fukwe.",
    "dodoma": "**Dodoma**\n* The capital city of Tanzania.\n* Known for its agriculture, commerce, and livestock keeping.\n\n*Kiswahili:* Dodoma ni mji mkuu wa Tanzania, maarufu kwa kilimo na biashara.",
    "lake victoria": "**Lake Victoria**\n* The largest lake in Africa.\n* A major source of fish and water transport.\n\n*Kiswahili:* Ziwa Victoria ni ziwa kubwa zaidi Afrika.",
    "default": "**Tanzania Tourism**\n* Tanzania is a beautiful country with many attractions.\n* Popular destinations include Serengeti, Zanzibar, and Mount Kilimanjaro.\n\n*Kiswahili:* Tanzania ni nchi nzuri yenye vivutio kama Serengeti na Zanzibar."
}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/ask-ai', methods=['POST'])
def ask_ai():
    data = request.get_json()
    user_question = data.get('question', '')
    history = data.get('history', [])

    if not user_question:
        return jsonify({"error": "Tafadhali andika swali lako."}), 400

    # Tengeneza ujumbe kwa Groq
    messages = [{"role": "system", "content": SYSTEM_INSTRUCTION}]
    for msg in history[-2:]: # Chukua historia fupi tu kwa ajili ya kasi
        messages.append({"role": msg['role'], "content": msg['text']})
    messages.append({"role": "user", "content": user_question})

    # =========================================================================
    # MFUMO WA TIMEOUT: Tunampa Groq sekunde 4 PEKEE aje na jibu
    # =========================================================================
    def call_groq():
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            stream=False, # Tunachukua majibu yote kwa mpigo ili kuepuka kukwama
            temperature=0.5,
            max_tokens=250
        )
        return response.choices[0].message.content

    try:
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(call_groq)
            # Subiri sekunde 4 tu. Kama hazijatosha, inarusha TimeoutError
            groq_answer = future.result(timeout=4) 

        def generate():
            # Tunagawa jibu katika chunks ili kufanana na mfumo wa streaming
            chunk_size = 10
            for i in range(0, len(groq_answer), chunk_size):
                yield json.dumps({"text": groq_answer[i:i+chunk_size]}) + "\n"
                
        return Response(generate(), mimetype='application/x-ndjson')

    except concurrent.futures.TimeoutError:
        print("DHARURA: Groq imechelewa kupitisha sekunde 4. Inatumia akiba.")
        return use_fallback(user_question)
    except Exception as e:
        print(f"DHARURA: Groq imeshindwa. Kosa: {e}")
        return use_fallback(user_question)

def use_fallback(question):
    q_lower = question.lower()
    fallback_text = FALLBACK_ANSWERS["default"]
    
    # Tafuta neno muhimu kwenye swali
    for key in FALLBACK_ANSWERS.keys():
        if key in q_lower:
            fallback_text = FALLBACK_ANSWERS[key]
            break
            
    def generate_fallback():
        # Tunatuma jibu lote kwa mpigo mmoja
        yield json.dumps({"text": fallback_text}) + "\n"
        
    return Response(generate_fallback(), mimetype='application/x-ndjson')

if __name__ == '__main__':
    print("==================================================")
    print("TANZANIA AI - GROQ BULLETPROOF SERVER INAANZA...")
    print("Fungua browser: http://127.0.0.1:5000")
    print("==================================================")
    # host='0.0.0.0' inakuruhusu kuitumia kwenye mtandao wa ndani (LAN)
    app.run(debug=True, host='0.0.0.0', port=5000)