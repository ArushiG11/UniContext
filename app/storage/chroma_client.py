from chromadb import PersistentClient

# Path where Chroma will store its data on disk
CHROMA_PATH = "./chroma-data"

_client =  None

# On first call, get_client() creates a PersistentClient. Chroma stores everything on disk. So we need to store the path to the data on disk.

# get_collection(): returns a collection named "unicontent" where you’ll store:
# documents (chunks of text)
# embeddings (vectors)
# metadatas (course_id, source_type, etc.)

# Calls get_or_create_collection("unicontent").
# Chroma creates this collection if it doesn’t exist, or re-opens it if it does.


def get_client() -> PersistentClient:
    """
    Singleton-style accessor for the Chroma PersistentClient.
    """
    global _client
    if _client is None:
        _client = PersistentClient(path=CHROMA_PATH)
    return _client


def get_collection():
    """
    Get or create the main collection for UniContext.
    We keep one collection with a 'course_id' metadata field.
    """
    client = get_client()
    collection = client.get_or_create_collection(
        name="unicontent",
        metadata={"description": "UniContext course materials", "hnsw:space": "cosine",},
        
    )
    return collection
