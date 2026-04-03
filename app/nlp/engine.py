import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoModelForSeq2SeqLM
from peft import PeftModel
import os

class MentalHealthBot:
    def __init__(self):
        # 1. Setup Paths (Relative to this file)
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.adapter_path = os.path.join(base_dir, "models", "student-counselor-adapter")
        self.base_model_id = "unsloth/Llama-3.2-1B-Instruct"

        # 2. Determine Device (GPU vs CPU) - DO THIS FIRST
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"🔄 [Engine] System detected: {self.device.upper()}")

        # 3. Load Translator
        print("🔄 [Engine] Loading Translator...")
        try:
            self.trans_tokenizer = AutoTokenizer.from_pretrained(
                "mesolitica/translation-t5-small-standard-bahasa-cased", 
                use_fast=False, 
                local_files_only=True
            )
            self.trans_model = AutoModelForSeq2SeqLM.from_pretrained(
                "mesolitica/translation-t5-small-standard-bahasa-cased", 
                local_files_only=True
            )
            
            # --- CRITICAL FIX: Move Translator to GPU ---
            self.trans_model.to(self.device)
            # --------------------------------------------
            
        except Exception as e:
            print(f"❌ [Engine] Error loading Translator: {e}")
            raise e

        # 4. Load Llama-3 Brain
        print("🔄 [Engine] Loading Llama-3 Brain...")
        try:
            # Load Base Model
            self.base_model = AutoModelForCausalLM.from_pretrained(
                self.base_model_id,
                device_map=None, # We handle device manually below
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                local_files_only=True,
            )
            self.base_model.to(self.device)

            # Load Your Fine-Tuning (Adapter)
            self.model = PeftModel.from_pretrained(
                self.base_model, 
                self.adapter_path, 
                local_files_only=True
            )
            self.model.to(self.device)
            
            self.tokenizer = AutoTokenizer.from_pretrained(self.base_model_id, local_files_only=True)
            print("✅ [Engine] Bot Successfully Loaded on GPU!")
            
        except Exception as e:
            print(f"❌ [Engine] Error loading Llama model: {e}")
            print(f"   Check path: {self.adapter_path}")
            raise e

    def generate_response(self, user_input, history=[]):
        try:
            # A. Translate (Malay -> English)
            # Note: We must move inputs to device too!
            trans_inputs = self.trans_tokenizer("terjemah ke Inggeris: " + user_input, return_tensors="pt")
            trans_inputs = trans_inputs.to(self.device) 
            
            trans_out = self.trans_model.generate(**trans_inputs, max_new_tokens=100)
            eng_text = self.trans_tokenizer.decode(trans_out[0], skip_special_tokens=True)
            
            # B. Generate Advice (Llama)
            # System Prompt
            messages = [
                {"role": "system", "content": "You are a supportive student peer counselor. You have access to the conversation history and can remember what the user told you previously. Keep answers short, warm, and supportive."}
            ]
            
            # Inject Usage History (if any)
            if history:
                 messages.extend(history)

            # Append Current User Input
            messages.append({"role": "user", "content": eng_text})
            
            # Tokenize & Move to GPU
            prompt = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)

            # Generate
            outputs = self.model.generate(
                **inputs, 
                max_new_tokens=150, 
                do_sample=True, 
                temperature=0.6,
                pad_token_id=self.tokenizer.eos_token_id
            )
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Clean up response
            if "assistant" in response:
                response = response.split("assistant")[-1].strip()
                
            return response
            
        except Exception as e:
            print(f"Error generating response: {e}")
            return "Maaf, saya ada masalah teknikal sebentar. Boleh cuba lagi?"

# Create the instance here so Flask imports a ready-to-use bot
bot_engine = MentalHealthBot()