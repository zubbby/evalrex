from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import ContactMessage
from .serializers import ContactMessageSerializer, CreateContactMessageSerializer


class CreateContactMessageView(APIView):
    """Create a new contact message."""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = CreateContactMessageSerializer(data=request.data)
        if serializer.is_valid():
            ContactMessage.objects.create(
                name=serializer.validated_data['name'],
                email=serializer.validated_data['email'],
                subject=serializer.validated_data.get('subject', ''),
                message=serializer.validated_data['message']
            )

            try:
                from emails.services import EmailService
                EmailService.send_contact_acknowledgment(
                    serializer.validated_data['email'],
                    serializer.validated_data['name'],
                    serializer.validated_data.get('subject', '') or '',
                )
            except Exception:
                pass

            return Response({
                'message': 'Thank you for your message. We will get back to you soon.'
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Admin views
class ContactMessageListView(generics.ListAPIView):
    """List contact messages for admin."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    serializer_class = ContactMessageSerializer
    queryset = ContactMessage.objects.all()


class ContactMessageDetailView(generics.RetrieveUpdateAPIView):
    """Get or update a contact message."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    serializer_class = ContactMessageSerializer
    queryset = ContactMessage.objects.all()
