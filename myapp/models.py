# myapp/models.py

from django.db import models
import os
import uuid
import json
import numpy as np
from insightface.app import FaceAnalysis
import cv2
# import faiss
# from django.core.cache import cache

# Initialize InsightFace (CPU mode)
face_model = FaceAnalysis()
face_model.prepare(ctx_id=-1)

# Initialize FAISS index for vector similarity search
# DIMENSION = 512
# index = faiss.IndexFlatIP(DIMENSION)  # Inner product for cosine similarity
# criminal_ids = []  # Map FAISS index to criminal IDs

# --- Utility Functions ---

def get_criminal_image_path_front(instance, filename):
    ext = filename.split('.')[-1]
    unique_id = uuid.uuid4().hex[:8]
    filename = f"{instance.name}_{unique_id}_front.{ext}"
    return os.path.join("criminal_images", filename)

def get_criminal_image_path_left(instance, filename):
    ext = filename.split('.')[-1]
    unique_id = uuid.uuid4().hex[:8]
    filename = f"{instance.name}_{unique_id}_left.{ext}"
    return os.path.join("criminal_images", filename)

def get_criminal_image_path_right(instance, filename):
    ext = filename.split('.')[-1]
    unique_id = uuid.uuid4().hex[:8]
    filename = f"{instance.name}_{unique_id}_right.{ext}"
    return os.path.join("criminal_images", filename)

def extract_face_encoding(image_path):
    try:
        image = cv2.imread(image_path)
        faces = face_model.get(image)
        if faces:
            return faces[0].embedding  # 512-d vector
    except Exception as e:
        print(f"Encoding error: {e}")
    return None

# def update_faiss_index():
#     """Update FAISS index with all criminal encodings"""
#     global index, criminal_ids
    
#     # Clear existing index
#     index = faiss.IndexFlatIP(DIMENSION)
#     criminal_ids = []
    
#     # Get all criminals with encodings
#     criminals = Criminal.objects.exclude(face_encoding=None)
    
#     if criminals.exists():
#         encodings = []
#         for criminal in criminals:
#             encoding = np.array(json.loads(criminal.face_encoding))
#             encodings.append(encoding)
#             criminal_ids.append(criminal.id)
        
#         if encodings:
#             encodings_array = np.array(encodings)
#             index.add(encodings_array)
#             print(f"FAISS index updated with {len(encodings)} encodings")

# def search_similar_faces(query_encoding, top_k=10, threshold=0.6):
#     """Search for similar faces using FAISS"""
#     if index.ntotal == 0:
#         update_faiss_index()
    
#     if index.ntotal == 0:
#         return []
    
#     # Normalize query encoding for cosine similarity
#     query_normalized = query_encoding / np.linalg.norm(query_encoding)
#     query_reshaped = query_normalized.reshape(1, -1)
    
#     # Search FAISS index
#     similarities, indices = index.search(query_reshaped, min(top_k, index.ntotal))
    
#     results = []
#     for i, (similarity, idx) in enumerate(zip(similarities[0], indices[0])):
#         if similarity >= threshold:
#             criminal_id = criminal_ids[idx]
#             criminal = Criminal.objects.get(id=criminal_id)
#             results.append({
#                 'criminal': criminal,
#                 'similarity': float(similarity)
#             })
    
#     return results

# --- Model ---

class Criminal(models.Model):
    # name = models.CharField(max_length=100, db_index=True)
    case_info = models.TextField()

    image_front = models.ImageField(upload_to=get_criminal_image_path_front)
    image_left = models.ImageField(upload_to=get_criminal_image_path_left)
    image_right = models.ImageField(upload_to=get_criminal_image_path_right)

    face_encoding = models.TextField(null=True, blank=True, db_index=True)  # JSON-encoded 512-d vector
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    # class Meta:
    #     indexes = [
    #         models.Index(fields=['name']),
    #         models.Index(fields=['created_at']),
    #     ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # is_new = self.pk is None
        super().save(*args, **kwargs)

        # Only extract if face_encoding is empty
        if self.image_front and not self.face_encoding:
            encoding = extract_face_encoding(self.image_front.path)
            if encoding is not None:
                self.face_encoding = json.dumps(encoding.tolist())
                super().save(update_fields=['face_encoding'])
                
    #             # Update FAISS index
    #             update_faiss_index()

    # def delete(self, *args, **kwargs):
    #     super().delete(*args, **kwargs)
    #     # Update FAISS index after deletion
    #     update_faiss_index()
