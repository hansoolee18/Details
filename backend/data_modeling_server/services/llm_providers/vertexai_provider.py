from typing import List
from langchain_google_vertexai import ChatVertexAI
from langchain_core.callbacks import StreamingStdOutCallbackHandler
from langchain_core.embeddings import Embeddings
from google.auth import load_credentials_from_file
import vertexai
from vertexai.language_models import TextEmbeddingModel
import os

from config import CustomSettings
from errors.llm_errors import ConfigurationError, EmbeddingsInitializationError, LLMInitializationError
from models.shared import LLMProvider
from utils.llm_logger import AllChainDetails

from langchain_core.globals import set_debug
set_debug(True)


class VertexAITextEmbeddings(Embeddings):
    """Custom embeddings using Vertex AI SDK directly (supports gemini-embedding-001)."""
    def __init__(self, model_name: str, project: str, credentials):
        self.model_name = model_name
        self.project = project
        self.credentials = credentials
        vertexai.init(project=project, credentials=credentials)
        self._model = TextEmbeddingModel.from_pretrained(model_name)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        results = []
        batch_size = 5
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            embeddings = self._model.get_embeddings(batch)
            results.extend([e.values for e in embeddings])
        return results

    def embed_query(self, text: str) -> List[float]:
        result = self._model.get_embeddings([text])
        return result[0].values


class VertexAIProvider(LLMProvider):
    def __init__(self, settings: CustomSettings):
        self.settings = settings

    def _resolve_project_id(self, creds_path, project_id):
        if project_id:
            return project_id
        project_id = os.getenv("VERTEX_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT") or os.getenv("GCLOUD_PROJECT")
        if project_id:
            return project_id
        try:
            import json
            with open(creds_path) as f:
                data = json.load(f)
            project_id = data.get("quota_project_id") or data.get("project_id")
        except Exception:
            pass
        return project_id

    def _get_credentials(self):
        creds_path = self.settings.ai.providers["vertexai"].credentialsPath
        if not creds_path or not os.path.exists(creds_path):
            creds_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
        if not creds_path or not os.path.exists(creds_path):
            import pathlib
            adc = pathlib.Path.home() / "AppData" / "Roaming" / "gcloud" / "application_default_credentials.json"
            if adc.exists():
                creds_path = str(adc)
        return creds_path

    def get_llm(self, model_name, num_ctx, num_predict, temperature, random_seed):
        try:
            creds_path = self._get_credentials()
            if not creds_path or not os.path.exists(creds_path):
                raise ValueError("Google application credentials not found or invalid")
            creds, project_id = load_credentials_from_file(creds_path)
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = creds_path
            project_id = self._resolve_project_id(creds_path, project_id)
            if not project_id:
                raise ValueError("Vertex AI requires a PROJECT_ID in credentials file or .env")
            return ChatVertexAI(
                model_name=model_name,
                max_output_tokens=num_predict,
                temperature=temperature,
                callbacks=[StreamingStdOutCallbackHandler(), AllChainDetails()],
                project=project_id,
                credentials=creds,
            )
        except Exception as e:
            raise LLMInitializationError(f"Failed to initialize VertexAI LLM for model '{model_name}': {str(e)}")

    def get_embeddings(self, model_name):
        try:
            creds_path = self._get_credentials()
            if not creds_path or not os.path.exists(creds_path):
                raise ConfigurationError("Google application credentials not found or invalid")
            creds, project_id = load_credentials_from_file(creds_path)
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = creds_path
            project_id = self._resolve_project_id(creds_path, project_id)
            if not project_id:
                raise ValueError("Vertex AI requires a PROJECT_ID in credentials file or .env")
            effective_model = model_name or self.settings.ai.providers["vertexai"].textEmbedding
            print(effective_model, "embedding model_name")
            return VertexAITextEmbeddings(
                model_name=effective_model,
                project=project_id,
                credentials=creds,
            )
        except Exception as e:
            raise EmbeddingsInitializationError(f"Failed to initialize VertexAI embeddings for model '{model_name}': {str(e)}")

    def check_embedding_model(self, embedding_name: str):
        return super().check_embedding_model(embedding_name)

    def check_model(self, model_name: str):
        return super().check_model(model_name)
