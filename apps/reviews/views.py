from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import Review
from .serializers import ReviewCreateSerializer, ReviewListSerializer


class ReviewListView(generics.ListAPIView):
    serializer_class = ReviewListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = Review.objects.select_related('listing', 'booking', 'author')

        listing_id = self.request.query_params.get('listing_id')
        author_id = self.request.query_params.get('author_id')
        rating = self.request.query_params.get('rating')

        if listing_id:
            queryset = queryset.filter(listing_id=listing_id)
        if author_id:
            queryset = queryset.filter(author_id=author_id)
        if rating:
            queryset = queryset.filter(rating=rating)

        return queryset


class ReviewCreateView(generics.CreateAPIView):
    serializer_class = ReviewCreateSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review = serializer.save()

        return Response(
            ReviewListSerializer(review, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class ReviewDetailView(generics.RetrieveAPIView):
    serializer_class = ReviewListSerializer
    permission_classes = [AllowAny]
    queryset = Review.objects.select_related('listing', 'booking', 'author')