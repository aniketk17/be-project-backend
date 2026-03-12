from langchain.document_loaders import PyPDFLoader, OnlinePDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.embeddings import HuggingFaceBgeEmbeddings
from flask import Flask, request, jsonify
import PyPDF2
import io
from langchain.docstore.document import Document

# Redis dependencies
import numpy as np
import pandas as pd
import redis
import requests
from redis.commands.search.field import (
    NumericField,
    TagField,
    TextField,
    VectorField,
)
from flask_cors import CORS
from openai import OpenAI
from redis.commands.search.indexDefinition import IndexDefinition, IndexType
from redis.commands.search.query import Query

# Sentence Transformers
from sentence_transformers import SentenceTransformer
from langchain_community.document_loaders import TextLoader
import os
from langchain.output_parsers import PydanticOutputParser
from pydantic import BaseModel, ValidationError, Field


TOGETHER_API_KEY = "9895541029900aeaddbc97500a5050a1f1b91fea89ffbf02a3567ee2e924acf8"
client = OpenAI(
  api_key="key_CYnFhHUh9PS3gc9vTBZfQ",
  base_url='https://api.together.xyz/v1',
)

#Pydantic class and output parser
class Remedy(BaseModel):
    title : str
    description: str
    impact : str
    audit: str
    remediation: str

parser = PydanticOutputParser(pydantic_object=Remedy)

#convert strings to Document Objects
def str_to_doc(text, name):
    folder_name = 'docs'
    if not os.path.exists(folder_name):
        os.makedirs(folder_name)
    file_name = name + '.txt'
    path = os.path.join(folder_name, file_name)
    with open(path, "w") as file:
        file.write(text)
    loader = TextLoader(path)
    return loader.load()

# Extract text from PDF and chunk it
def extract_text(url):
    '''
    Extracts data from the supabase public URL, splits the text into chunks, and returns the list of chunks.
    '''
    response = requests.get(url)
    pdf_content = io.BytesIO(response.content)
    pdf_reader = PyPDF2.PdfReader(pdf_content)
    text = ''
    for page_number in range(len(pdf_reader.pages)):
        text += pdf_reader.pages[page_number].extract_text()

    text = text.encode('ascii', 'backslashreplace').decode('ascii', 'ignore')
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=300)
    chunks = text_splitter.split_text(text)
    docs = []
    for i, chunk in enumerate(chunks):
        docs.append(Document(page_content=chunk))
    
    return docs

# Function to interact with the language model
def askLLM(prompt):
    completion = client.chat.completions.create(
        model="mistralai/Mixtral-8x7B-Instruct-v0.1",
        messages=[
          {
            "role": "user",
            "content": prompt,
          }
        ],
        n=1,
        max_tokens=4000,
        temperature=0.1,
        top_p=0.9,
    )
    return completion.choices[0].message.content

# Connect to Redis
redis_client = redis.Redis(host="localhost", port=6379, decode_responses=True, password="mypassword")

# Cache document chunks to Redis
def cache_to_redis(client, docs, user_id):
    pipeline = client.pipeline()
    for i, description in enumerate(docs, start=1):
        content = {
            "description": description.page_content
        }
        redis_key = f"{user_id}:{i:03}"
        pipeline.json().set(redis_key, "$", content)
    res = pipeline.execute()
    return res

# Sort Redis keys by user ID
def sort_by_keys(user_id, client):
    keys = sorted(client.keys(f"{user_id}:*"))
    return keys

# Embed chunks and store them in Redis
embedder = SentenceTransformer("msmarco-distilbert-base-v4")
def generate_embeddings_to_redis(client, keys, user_id, embedder):
    descriptions = client.json().mget(keys, "$.description")
    descriptions = [item for sublist in descriptions for item in sublist]
    
    # Encode chunks and store in Redis
    embeddings = embedder.encode(descriptions).astype(np.float32).tolist()
    pipeline = client.pipeline()
    
    for key, embedding in zip(keys, embeddings):
        pipeline.json().set(key, "$.description_embeddings", embedding)
    
    res = pipeline.execute()
    
    # Define vector schema for similarity search
    VECTOR_DIMENSION = len(embeddings[0])
    schema = (
        TextField("$.description", as_name="description"),
        VectorField(
            "$.description_embeddings",
            "FLAT",
            {
                "TYPE": "FLOAT32",
                "DIM": VECTOR_DIMENSION,
                "DISTANCE_METRIC": "COSINE",
            },
            as_name="vector",
        ),
    )
    
    definition = IndexDefinition(prefix=[f"{user_id}:"], index_type=IndexType.JSON)
    res = client.ft(user_id).create_index(fields=schema, definition=definition)
    return res

# Retrieve information about the Redis index
def get_info(client, user_id):
    info = client.ft(f"{user_id}").info()
    num_docs = info["num_docs"]
    indexing_failures = info["hash_indexing_failures"]
    print(num_docs, indexing_failures)

# Encode the user's query for similarity search
def encode_query(user_query, embedder):
   encoded_queries = embedder.encode(user_query).astype(np.float32).tolist()
   return encoded_queries

# Build prompt for the model
def getPrompt(conversation):
    prompt = f"""You are a smart AI assistant responsible for summarizing user conversations. Return the output in a structured format. The summaries should be short, concise, and to the point.
    
    User conversation: {conversation}
    """
    return prompt

# Flask app initialization
app = Flask(__name__)
CORS(app)

# Endpoint to process and embed document
@app.route('/embed', methods=['POST'])
def submit_url():
    data = request.get_json()
    if 'user_id' not in data or 'url' not in data:
        return jsonify({'error': 'user_id and url are required'}), 400
    
    user_id = data['user_id']
    download_url = data['url']
    print(user_id)
    print(download_url)
    try:
        extracted_text = extract_text(download_url)
        cache_to_redis(redis_client, extracted_text, user_id)
        keys = sort_by_keys(user_id, redis_client)
        res = generate_embeddings_to_redis(redis_client, keys, user_id, embedder)
    
        return jsonify({'message': res}), 200
    except Exception as e:
        print(e)
        return jsonify({'message': "error"}), 500

# Endpoint to search for similar chunks
@app.route("/search", methods=['POST'])
def get_response():
    data = request.get_json()
    if 'user_id' not in data or 'message' not in data:
        return jsonify({'error': 'user_id and message are required'}), 400
    
    user_id = data['user_id']
    message = data['message']
    
    encoded_queries = encode_query(message, embedder)
    query = (
        Query('(*)=>[KNN 10 @vector $query_vector AS vector_score]')
        .sort_by('vector_score')
        .return_fields('vector_score', 'description')
        .dialect(2)
    )
    
    similarity_search = redis_client.ft(user_id).search(query, {"query_vector": np.array(encoded_queries, dtype=np.float32).tobytes()}).docs
    print(similarity_search)
    # Collect top 3 results
    model_context = ""
    for i in similarity_search:
        model_context += i.description + "\n"
    
    if user_id not in redis_client.execute_command('FT._LIST'):
        return jsonify({'message': "No vector index found"}), 500
    
    prompt = f"""You are a smart AI assistant responsible for structuring information from Audit documents so that they can be used to execute shell script for various operating system.

    You have the title and the context avaliable. The context will also contain data for other titles, make sure you only consider the title given.

    Title: {message}
    
    Context: {model_context}
    
    Key points while creating the json:
     - If there is no bash script found for audit or remediation, you can use your own knowledge to provide the bash code based on the context.
        Only include the bash script for remediation and audit.
     - The audit and remediation scripts should be strictly made for containers inside a Ubuntu docker container hence avoid using commands like systemctl.

    Use the above information and return the solution in the following json format:
    ```json
    {{
        "title": "Topic title as provided",
        "description": "Description as provided",
        "impact" : "Severity and imact as provided",
        "audit" : "executable Bash script for Auditing in a docker container. The Audit scripts should be such that if it fails, the output should be FAIL else PASS (nothing else apart from an executable script should be there)",
        "remediation": "executable Bash script for remediation to ensure audit script passes. Avoid comments, and keep only bash script (nothing else apart from an executable script should be there)"
    }}

    Refer to the context but if some data is missing to provide the result, you can use your own knowledge but when it comes to audit and remedy scripts, strictly refer the provided context
    
    """
    max_attempts = 5

    completion = askLLM(prompt)
    for attempt in range(1, max_attempts + 1):
        completion = askLLM(prompt)
        print(completion)
        try:
            results_values = parser.parse(completion)
        except ValidationError as e:
            if attempt == max_attempts:
                return jsonify({'error': 'Failed to validate response after 5 attempts'}), 500
            else:
                continue
        except:
            if attempt == max_attempts:
                return jsonify({'error': 'Failed to decode JSON response after 5 attempts'}), 500
            else:
                continue
        return results_values.model_dump_json(), 200


    return jsonify({'completion': completion})

# Refresh Redis database
@app.route("/refresh", methods=["GET"])
def refresh():
    try:
        redis_client.flushdb()
        return jsonify({'Status': "Ok"})
    except:
        return jsonify({'error': "error"})

# Endpoint to process and summarize text
@app.route('/process_text', methods=['POST'])
def process_text():
    if request.method == 'POST':
        data = request.json
        if 'text' in data:
            text = data['text']
            print(text)
            prompt = getPrompt(text)
            processed_text = askLLM(prompt)
            
            return jsonify({'processed_text': processed_text})
        else:
            return jsonify({'error': 'Text data not provided in the request'}), 400
    else:
        return jsonify({'error': 'Only POST requests are allowed'}), 405

@app.route("/chat", methods=["POST"])
def chat_response():
    data = request.get_json()

    # Validate input
    if 'os_version' not in data or 'message' not in data:
        return jsonify({'error': 'os_version and message are required'}), 400
    
    os_version = data['os_version']  # Use os_version as user_id
    message = data['message']  # User's query message
    
    # Encode the user query
    encoded_queries = encode_query(message, embedder)
    
    # Create a Redis search query with os_version and vector similarity
    query = (
        Query(f'(*)=>[KNN 5 @vector $query_vector AS vector_score]')
        .sort_by('vector_score')
        .return_fields('vector_score', 'description')
        .dialect(2)
    )
    
    # Perform the search in Redis using os_version as the user_id
    similarity_search = redis_client.ft(os_version).search(query, {"query_vector": np.array(encoded_queries, dtype=np.float32).tobytes()}).docs
    
    # Collect the context from the top results
    model_context = ""
    for result in similarity_search:
        model_context += result.description + "\n"

    # Build the prompt for the language model (LLM) with the context
    prompt = f"""
    You are an intelligent AI assistant responsible for creating a markdown formatted solution based on the provided context. 
    The context includes descriptions from various audit documents related to the user's query. 
    Focus on the OS version {os_version} and the specific title provided by the user. 
    

    User Query: {message}

    Answer the user query specific to the title in the best way possible. Be short and consise with your answer. Prevent Huge results, while providing all information.

    Context: {model_context}

    Key Considerations when generating the output:
     - Use bulletpoints, spacing and markdown to structure your answer like a readme.md file.
     - Be concise with your answer
    """
    
    # Send the prompt to the language model for completion
    completion = askLLM(prompt)
    
    # Return the LLM's response directly
    return jsonify({'response': completion}), 200


# Run the Flask app
if __name__ == '__main__':
    app.run(host="localhost", debug=True)
