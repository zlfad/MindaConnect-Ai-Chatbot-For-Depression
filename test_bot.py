import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoModelForSeq2SeqLM
from peft import PeftModel
import time
import os
from colorama import Fore, Style, init

# Initialize colors for Windows terminal
init(autoreset=True)

# --- CONFIGURATION ---
# Correct path based on your folder structure
ADAPTER_PATH = "./app/nlp/models/student-counselor-adapter"
BASE_MODEL_ID = "unsloth/Llama-3.2-1B-Instruct"

def load_system():
    print(f"{Fore.YELLOW}--- SYSTEM STARTUP ---")
    
    # Determine Device (GPU vs CPU)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"{Fore.CYAN}[INFO] Running on: {device.upper()}")

    # 1. Load Translator (The Ears)
    print(f"{Fore.CYAN}[1/2] Loading Translator (Mesolitica)...")
    try:
        # CRITICAL FIX: use_fast=False prevents the " " " bug on Windows
        trans_tokenizer = AutoTokenizer.from_pretrained("mesolitica/translation-t5-small-standard-bahasa-cased", use_fast=False)
        trans_model = AutoModelForSeq2SeqLM.from_pretrained("mesolitica/translation-t5-small-standard-bahasa-cased")
        trans_model.to(device) # Move to GPU if available
    except Exception as e:
        print(f"{Fore.RED}❌ Error loading Translator: {e}")
        raise e

    # 2. Load Brain (The AI)
    print(f"{Fore.CYAN}[2/2] Loading Brain (Llama-3.2 + Adapter)...")
    try:
        # Load Base Model
        # CRITICAL FIX: device_map=None prevents the 'meta device' crash on Windows
        base_model = AutoModelForCausalLM.from_pretrained(
            BASE_MODEL_ID,
            device_map=None, 
            torch_dtype=torch.float16
        )
        base_model.to(device)
        
        # Load YOUR Fine-Tuning
        print(f"{Fore.CYAN}      -> Merging Student Counselor Adapter...")
        model = PeftModel.from_pretrained(base_model, ADAPTER_PATH)
        model.to(device)
        
        tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_ID)
        
    except Exception as e:
        print(f"{Fore.RED}❌ Error loading Llama Model: {e}")
        print(f"{Fore.RED}Check if '{ADAPTER_PATH}' exists and contains 'adapter_config.json'")
        raise e
    
    print(f"\n{Fore.GREEN}✅ SYSTEM READY! Type 'quit' to exit.\n")
    return trans_model, trans_tokenizer, model, tokenizer, device

def main():
    try:
        trans_model, trans_tokenizer, model, tokenizer, device = load_system()
    except:
        return # Stop if loading failed

    while True:
        user_input = input(f"{Fore.WHITE}You (Malay): ")
        if user_input.lower() in ["exit", "quit"]: break
        
        start_t = time.time()

        # --- A. TRANSLATE ---
        try:
            inputs = trans_tokenizer("terjemah ke Inggeris: " + user_input, return_tensors="pt")
            inputs = inputs.to(device)
            
            translated_tokens = trans_model.generate(**inputs, max_new_tokens=100)
            eng_text = trans_tokenizer.decode(translated_tokens[0], skip_special_tokens=True)
            print(f"{Fore.LIGHTBLACK_EX}   [Internal Thought]: {eng_text}")
        except Exception as e:
            print(f"{Fore.RED}Translation failed: {e}")
            eng_text = user_input

        # --- B. GENERATE ---
        messages = [
            {"role": "system", "content": "You are a supportive student peer counselor. Keep answers short, warm, and supportive."},
            {"role": "user", "content": eng_text}
        ]
        
        prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(prompt, return_tensors="pt").to(device)

        outputs = model.generate(
            **inputs, 
            max_new_tokens=150, 
            do_sample=True, 
            temperature=0.6,
            pad_token_id=tokenizer.eos_token_id
        )
        response = tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Clean up response
        if "assistant" in response:
            response = response.split("assistant")[-1].strip()

        # Calculate Speed
        duration = time.time() - start_t
        print(f"{Fore.YELLOW}Bot: {response}")
        print(f"{Fore.BLUE}   (Latency: {duration:.2f}s)\n")

if __name__ == "__main__":
    main()