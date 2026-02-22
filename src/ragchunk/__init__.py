"""ragchunk — Domain-aware chunking for technical documentation RAG pipelines."""

from ragchunk.chunk import Chunk
from ragchunk.chunker import DocumentChunker
from ragchunk.pipeline import ChunkingPipeline

__version__ = "0.1.0"
__all__ = ["Chunk", "DocumentChunker", "ChunkingPipeline", "__version__"]
