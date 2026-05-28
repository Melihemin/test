import requests
import json

def run_ollama_request():
    url = "http://localhost:11434/api/generate"
    
    payload = {
        "model": "llama3.2",
        "prompt": "Bana çok kısa bir Python fonksiyonu yaz.",
        "stream": False, # Tek seferde tüm cevabı almak için False
        "options": {
            "temperature": 0.0,
            "num_predict": 100 # Modelin üreteceği maksimum token (testleri eşitlemek için iyi bir ayar)
        }
    }
    
    headers = {
        "Content-Type": "application/json"
    }

    # İsteği gönder
    response = requests.post(url, data=json.dumps(payload), headers=headers)
    
    if response.status_code == 200:
        result = response.json()
        print("Model Cevabı:\n", result['response'])
        
        # Benchmark için faydalı olabilecek ekstra metrikler
        print(f"\n--- Metrikler ---")
        print(f"Toplam Süre: {result.get('total_duration', 0) / 1e9:.2f} saniye")
        print(f"Üretilen Token: {result.get('eval_count', 0)}")
        
        return result['response']
    else:
        print(f"Hata oluştu: {response.status_code}")
        return None

if __name__ == "__main__":
    run_ollama_request()