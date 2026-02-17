# Telegram Bot Memory

A simple way to add memory to your Telegram bot without using complex algorithms or external programs.

---

## How It Works

1. **Check or Create Memory File**  
   After the first message from a user, the bot checks for the presence of a file:  memory{user_id}.json
   located in the folder specified by `BASE_DIR` (variable in `main.py`).  
  - If it doesn't exist → the bot creates it.  
  - If it exists → it simply verifies its presence.

2. **Store Requests and Responses**  
Every request and response is stored in the user's JSON file.  
- You can configure the `SHORT` memory limit yourself to optimize memory or improve performance.  
- These requests are considered part of `SHORT` memory.

3. **Summarize When Limit Is Reached**  
When the `LIMIT` is reached, a new request is sent to the AI with all recorded requests and responses, asking it to summarize and extract important facts.  
- The result is saved to the user's file.

4. **Message Structure to AI**  
Each message sent to the bot is structured as follows:  
AI Persona → Summarized Memory → SHORT Memory → User Request

---

## Notes

- This method is a simple workaround suitable for small projects.  
- You can easily modify it: change values, tweak memory limits, or use a different AI model.  
- The memory system has been tested with the Xiaomi Flash language model.

---

## Contact

Discord: `squerddr`



