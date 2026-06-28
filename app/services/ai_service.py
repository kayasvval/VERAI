import base64
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from app.core.config import UPLOADS_DIR

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

class AIService:
    @staticmethod
    def encode_image(image_path):
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')

    @staticmethod
    def analyze_clothing(image_path):
        base64_image = AIService.encode_image(image_path)
        
        prompt = """
        Analyze this clothing item and return a JSON object with:
        - "category": (one of: top, bottom, outerwear, shoes, dress, accessory)
        - "name": (clear name, e.g. "White Cotton T-shirt")
        - "color": (primary color)
        - "fabric": (likely fabric, e.g. "denim", "cotton")
        - "style_tags": (list of tags, e.g. ["minimal", "casual", "summer"])
        
        Return ONLY the JSON object.
        """
        
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            response_format={ "type": "json_object" }
        )
        
        return json.loads(response.choices[0].message.content)

    @staticmethod
    def _build_visual_contents(closet_items):
        visual_contents = []
        max_images = 8

        for item in closet_items[:max_images]:
            image_url = getattr(item, "image_url", None)
            if not image_url:
                continue

            # Local uploads are encoded directly so the model can inspect them.
            if image_url.startswith("/uploads/"):
                local_path = UPLOADS_DIR / image_url.split("/uploads/", 1)[1]
                if local_path.exists():
                    try:
                        encoded = AIService.encode_image(str(local_path))
                        visual_contents.append({
                            "type": "text",
                            "text": f"Parça: {item.name or 'Ürün'} ({item.category or 'diğer'})"
                        })
                        visual_contents.append({
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{encoded}"}
                        })
                    except Exception:
                        continue
                continue

            # Remote URLs can be passed as-is.
            if image_url.startswith("http://") or image_url.startswith("https://"):
                visual_contents.append({
                    "type": "text",
                    "text": f"Parça: {item.name or 'Ürün'} ({item.category or 'diğer'})"
                })
                visual_contents.append({
                    "type": "image_url",
                    "image_url": {"url": image_url}
                })

        return visual_contents

    @staticmethod
    def suggest_outfit(weather, style, closet_items, regenerate=False, language="tr"):
        closet_text = "\n".join([
            f"- Dahili referans (yalnızca JSON \"item_ids\" alanında kullan, metinde asla yazma): {item.id} | "
            f"İsim: {item.name}, Kategori: {item.category}, Renk: {item.color}, Kumaş: {item.fabric}, "
            f"Stil: {', '.join(item.style_tags if item.style_tags else [])}"
            for item in closet_items
        ])

        prompt = f"""
        Sen VERAI Premium için uzman bir moda stilistisin.

        Kullanıcının dolabı (aşağıdaki sayılar yalnızca JSON çıktısındaki item_ids için geçerlidir):
        {closet_text}

        Koşullar:
        Hava durumu: {weather}
        Tercih edilen stil: {style}

        GÖREV:
        1. Kullanıcının dolabından en uygun kombini seç.
        2. Ürün görsellerini ve isim/renk/kategori/kumaş bilgilerini kullan.
        3. Seçtiğin parçaları ve kombinin neden uyumlu olduğunu açıkla.
        4. Moda önerilerini seçilen stile göre şekillendir.

        METİN İÇİN KESİN KURALLAR:
        - "content" alanında ürün ID’si, dahili referans numarası, "ID 12" gibi ifadeler YAZMA.
        - Sadece parça adları, renkler ve kategorilerle doğal dilde anlat.
        - Dil: {language}

        FORMAT:
        - Okunaklı kısa paragraflar; uygunsa madde imleri (•) kullan.
        - {'Önceki öneriyi tekrarlama; farklı bir kombin kur.' if regenerate else 'En dengeli kombini seç.'}
        - Yanıtı yalnızca şu JSON ile ver:
        {{
            "content": "Kısa profesyonel kombin açıklaması (ID veya numara yok).",
            "item_ids": [1, 5, 8]
        }}
        """

        user_contents = [{"type": "text", "text": prompt}]
        user_contents.extend(AIService._build_visual_contents(closet_items))
        
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are a professional fashion stylist. Follow the requested language. Never put numeric product IDs or 'ID' references in the content field—only natural descriptions and piece names."},
                {"role": "user", "content": user_contents}
            ],
            response_format={ "type": "json_object" }
        )
        
        return json.loads(response.choices[0].message.content)
