# myapp/views.py

import json
import numpy as np
import cv2
from django.core.files.storage import default_storage
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.core.paginator import Paginator
from .models import Criminal, search_similar_faces
from .serializers import CriminalSerializer
from insightface.app import FaceAnalysis
import time

# Initialize InsightFace model
face_model = FaceAnalysis()
face_model.prepare(ctx_id=-1)

class CriminalListCreateView(APIView):
    def get(self, request):
        # Add pagination for large datasets
        page = request.GET.get('page', 1)
        page_size = request.GET.get('page_size', 50)
        
        criminals = Criminal.objects.all().order_by('-created_at')
        paginator = Paginator(criminals, page_size)
        
        try:
            criminals_page = paginator.page(page)
            serializer = CriminalSerializer(criminals_page, many=True)
            return Response({
                'results': serializer.data,
                'count': paginator.count,
                'total_pages': paginator.num_pages,
                'current_page': int(page)
            })
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def post(self, request):
        serializer = CriminalSerializer(data=request.data)
        if serializer.is_valid():
            start_time = time.time()
            criminal = serializer.save()
            processing_time = time.time() - start_time
            
            return Response({
                'data': serializer.data,
                'processing_time': f"{processing_time:.2f}s"
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class FaceMatchView(APIView):
    def post(self, request):
        start_time = time.time()
        
        image = request.FILES.get('image')
        if not image:
            return Response({'error': 'Image is required'}, status=status.HTTP_400_BAD_REQUEST)

        # Get search parameters
        threshold = float(request.data.get('threshold', 0.6))
        top_k = int(request.data.get('top_k', 10))

        try:
            # Save temporarily
            image_path = default_storage.save(f'temp/{image.name}', image)
            image_full_path = default_storage.path(image_path)

            # Load and extract embedding from uploaded image
            uploaded_image = cv2.imread(image_full_path)
            faces = face_model.get(uploaded_image)

            if not faces:
                return Response({'error': 'No face found in uploaded image'}, status=400)

            uploaded_encoding = faces[0].embedding

            # Use FAISS for fast similarity search
            matches = search_similar_faces(uploaded_encoding, top_k=top_k, threshold=threshold)
            
            processing_time = time.time() - start_time

            if matches:
                # Return top match
                best_match = matches[0]
                return Response({
                    "message": "Match found",
                    "processing_time": f"{processing_time:.2f}s",
                    "total_matches": len(matches),
                    "best_match": {
                        "name": best_match['criminal'].name,
                        "case_info": best_match['criminal'].case_info,
                        "similarity": best_match['similarity']
                    },
                    "all_matches": [
                        {
                            "name": match['criminal'].name,
                            "similarity": match['similarity']
                        } for match in matches[:5]  # Top 5 matches
                    ]
                })
            else:
                return Response({
                    "message": "No match found",
                    "processing_time": f"{processing_time:.2f}s"
                }, status=404)

        except Exception as e:
            return Response({
                'error': f'Processing error: {str(e)}',
                'processing_time': f"{time.time() - start_time:.2f}s"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CriminalStatsView(APIView):
    """API endpoint to get system statistics"""
    def get(self, request):
        total_criminals = Criminal.objects.count()
        criminals_with_encodings = Criminal.objects.exclude(face_encoding=None).count()
        
        return Response({
            'total_criminals': total_criminals,
            'criminals_with_encodings': criminals_with_encodings,
            'encoding_coverage': f"{(criminals_with_encodings/total_criminals*100):.1f}%" if total_criminals > 0 else "0%"
        })
