from django.contrib.auth import get_user_model
from rest_framework import viewsets, generics, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from .filters import LeadFilter
from .models import Lead, Note, ActivityLog
from .permissions import LeadPermission, IsAdmin
from .serializers import (
    EmailTokenObtainPairSerializer,
    LeadSerializer,
    LeadListSerializer,
    NoteSerializer,
    PublicLeadCaptureSerializer,
    UserSerializer,
)

User = get_user_model()


class EmailTokenObtainPairView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer


class PublicLeadCreateView(generics.CreateAPIView):
    """POST /api/public/leads/ — the unauthenticated capture form endpoint."""

    queryset = Lead.objects.all()
    serializer_class = PublicLeadCaptureSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lead = serializer.save(status=Lead.STATUS_NEW)
        ActivityLog.objects.create(
            lead=lead, actor=None, action=ActivityLog.ACTION_CREATED,
            detail="Submitted via public capture form",
        )
        return Response(
            {"message": "Thanks — we'll be in touch shortly."},
            status=status.HTTP_201_CREATED,
        )


class LeadViewSet(viewsets.ModelViewSet):
    """
    /api/leads/                 GET (list, paginated+filterable), POST (admin)
    /api/leads/{id}/            GET, PATCH, DELETE (admin only)
    /api/leads/{id}/notes/      POST — add a timestamped note
    /api/leads/{id}/assign/     POST — admin-only reassignment shortcut
    """

    queryset = Lead.objects.select_related("assigned_to").prefetch_related("notes__author", "activity__actor")
    permission_classes = [LeadPermission]
    filterset_class = LeadFilter
    search_fields = ["full_name", "email", "company"]
    ordering_fields = ["created_at", "updated_at", "status"]

    def get_serializer_class(self):
        if self.action == "list":
            return LeadListSerializer
        return LeadSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["request"] = self.request
        return ctx

    def perform_create(self, serializer):
        lead = serializer.save()
        ActivityLog.objects.create(
            lead=lead, actor=self.request.user, action=ActivityLog.ACTION_CREATED,
            detail="Created via admin dashboard",
        )

    def perform_update(self, serializer):
        old_status = self.get_object().status
        old_assignee = self.get_object().assigned_to_id
        lead = serializer.save()

        if lead.status != old_status:
            ActivityLog.objects.create(
                lead=lead, actor=self.request.user, action=ActivityLog.ACTION_STATUS_CHANGED,
                detail=f"{old_status} -> {lead.status}",
            )
        if lead.assigned_to_id != old_assignee:
            who = lead.assigned_to.email if lead.assigned_to else "unassigned"
            ActivityLog.objects.create(
                lead=lead, actor=self.request.user, action=ActivityLog.ACTION_ASSIGNED,
                detail=f"Assigned to {who}",
            )

    @action(detail=True, methods=["post"], permission_classes=[LeadPermission])
    def notes(self, request, pk=None):
        lead = self.get_object()
        serializer = NoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        note = serializer.save(lead=lead, author=request.user)
        ActivityLog.objects.create(
            lead=lead, actor=request.user, action=ActivityLog.ACTION_NOTE_ADDED,
            detail=note.content[:80],
        )
        return Response(NoteSerializer(note).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], permission_classes=[IsAdmin])
    def assign(self, request, pk=None):
        lead = self.get_object()
        user_id = request.data.get("user_id")
        target = User.objects.filter(id=user_id).first() if user_id else None
        old = lead.assigned_to_id
        lead.assigned_to = target
        lead.save(update_fields=["assigned_to", "updated_at"])
        if lead.assigned_to_id != old:
            ActivityLog.objects.create(
                lead=lead, actor=request.user, action=ActivityLog.ACTION_ASSIGNED,
                detail=f"Assigned to {target.email if target else 'unassigned'}",
            )
        return Response(LeadSerializer(lead, context={"request": request}).data)


class UserListView(generics.ListAPIView):
    """Admin-only: list users, used to populate the assignment dropdown."""

    queryset = User.objects.all().order_by("email")
    serializer_class = UserSerializer
    permission_classes = [IsAdmin]
    pagination_class = None
