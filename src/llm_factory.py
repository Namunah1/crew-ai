"""
LLM Factory - Provides best available free AI provider with fallback logic
Supports: Groq (fastest & free), Gemini (free tier), Cohere (free trial), Mistral (free experiments)
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Free provider configurations
PROVIDERS = {
    "groq": {
        "name": "Groq (Llama 3.3 70B)",
        "emoji": "⚡",
        "models": ["llama-3.3-70b-versatile", "mixtral-8x7b-32768"],
        "api_key_env": "GROQ_API_KEY"
    },
    "gemini": {
        "name": "Google Gemini",
        "emoji": "🔮",
        "models": ["gemini-2.0-flash"],
        "api_key_env": "GOOGLE_API_KEY"
    },
    "cohere": {
        "name": "Cohere Command-R",
        "emoji": "🦜",
        "models": ["command-r-plus"],
        "api_key_env": "COHERE_API_KEY"
    },
    "mistral": {
        "name": "Mistral AI",
        "emoji": "🌟",
        "models": ["mistral-small"],
        "api_key_env": "MISTRAL_API_KEY"
    },
    "openrouter": {
        "name": "OpenRouter (Free via Credits)",
        "emoji": "🤖",
        "models": ["meta-llama/llama-3-70b-instruct"],
        "api_key_env": "OPENROUTER_API_KEY"
    }
}


def get_provider_status():
    """Check which providers are configured and available"""
    status = {}
    for provider_id, provider_config in PROVIDERS.items():
        api_key = os.getenv(provider_config["api_key_env"], "")
        is_configured = bool(api_key and len(api_key) > 10)
        status[provider_id] = {
            "name": provider_config["name"],
            "emoji": provider_config["emoji"],
            "configured": is_configured,
            "models": provider_config["models"]
        }
    return status


def get_configured_providers():
    """Return list of configured provider IDs in priority order"""
    priority_order = ["groq", "gemini", "cohere", "mistral", "openrouter"]
    configured = []
    
    for provider_id in priority_order:
        provider_config = PROVIDERS.get(provider_id)
        if provider_config:
            api_key = os.getenv(provider_config["api_key_env"], "")
            if api_key and len(api_key) > 10:
                configured.append(provider_id)
    
    return configured


def get_best_llm(temperature=0.7, bind_tools=False, tools=None):
    """
    Get the best available free LLM provider with automatic fallback.
    
    Args:
        temperature: Temperature for LLM responses
        bind_tools: Whether to bind tools to the LLM
        tools: List of tools to bind (if bind_tools=True)
    
    Returns:
        Tuple of (llm_instance, provider_name_string)
    
    Raises:
        RuntimeError: If no providers are configured
    """
    configured = get_configured_providers()
    
    if not configured:
        raise RuntimeError(
            "❌ No free AI providers configured!\n"
            "Please set at least one API key in your .env file:\n\n"
            "- GROQ_API_KEY (recommended - fastest & free)\n"
            "- GOOGLE_API_KEY (Gemini)\n"
            "- COHERE_API_KEY (Command-R)\n"
            "- MISTRAL_API_KEY (Small)\n\n"
            "Get free API keys from:\n"
            "  Groq: https://console.groq.com\n"
            "  Gemini: https://aistudio.google.com\n"
            "  Cohere: https://dashboard.cohere.com\n"
            "  Mistral: https://console.mistral.ai"
        )
    
    # Try providers in priority order
    for provider_id in configured:
        try:
            if provider_id == "groq":
                from langchain_groq import ChatGroq
                llm = ChatGroq(
                    model="llama-3.3-70b-versatile",
                    temperature=temperature,
                    api_key=os.getenv("GROQ_API_KEY")
                )
                print(f"✅ Using Groq (Llama 3.3 70B) - Fastest & Free!")
                return (llm, "groq")
            
            elif provider_id == "gemini":
                from langchain_google_genai import ChatGoogleGenerativeAI
                llm = ChatGoogleGenerativeAI(
                    model="gemini-2.0-flash",
                    temperature=temperature,
                    api_key=os.getenv("GOOGLE_API_KEY")
                )
                print(f"✅ Using Google Gemini Flash - Free Tier")
                return (llm, "gemini")
            
            elif provider_id == "cohere":
                from langchain_cohere import ChatCohere
                llm = ChatCohere(
                    model="command-r-plus",
                    temperature=temperature,
                    api_key=os.getenv("COHERE_API_KEY")
                )
                print(f"✅ Using Cohere Command-R+ - Free Trial")
                return (llm, "cohere")
            
            elif provider_id == "mistral":
                from langchain_mistralai import ChatMistralAI
                llm = ChatMistralAI(
                    model="mistral-small",
                    temperature=temperature,
                    api_key=os.getenv("MISTRAL_API_KEY")
                )
                print(f"✅ Using Mistral Small - Free Experiments")
                return (llm, "mistral")
        
        except Exception as e:
            print(f"⚠️  {provider_id} failed: {e}, trying next...")
            continue
    
    # Fallback: raise error if all providers failed
    raise RuntimeError(
        "❌ All configured providers failed. Please check your API keys and internet connection."
    )


def get_openai_model(model_name: str = "gpt-4o-mini"):
    """
    For compatibility - maps to best free provider.
    Uses Groq Llama as OpenAI alternative.
    """
    try:
        llm, provider = get_best_llm(temperature=0.3)
        return llm
    except:
        raise RuntimeError("No free AI providers available. Please configure at least one API key.")
