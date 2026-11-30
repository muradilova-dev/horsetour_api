from datetime import date

from rest_framework import serializers

from .models import Booking, Category, Comment, Guide, Tour


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name"]


class GuideSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()

    class Meta:
        model = Guide
        fields = ["id", "name", "phone"]

    def get_name(self, obj) -> str:
        return obj.user.get_full_name() or obj.user.username


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="user.username", read_only=True)
    text = serializers.CharField(max_length=1000)

    class Meta:
        model = Comment
        fields = ["id", "author", "text", "created_at"]
        read_only_fields = ["id", "author", "created_at"]


class TourListSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.name")
    comments_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Tour
        fields = ["id", "title", "category", "price", "duration_hours", "comments_count"]


class TourDetailSerializer(serializers.ModelSerializer):
    category = CategorySerializer()
    guides = GuideSerializer(many=True)
    comments = CommentSerializer(many=True)

    class Meta:
        model = Tour
        fields = [
            "id", "title", "description", "category", "price", "duration_hours",
            "lat", "lon", "guides", "comments", "created_at",
        ]


class BookingSerializer(serializers.ModelSerializer):
    tour_title = serializers.CharField(source="tour.title", read_only=True)

    class Meta:
        model = Booking
        fields = ["id", "tour", "tour_title", "date", "time", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_date(self, value):
        if value < date.today():
            raise serializers.ValidationError("Нельзя купить тур на прошедшую дату.")
        return value

    def validate_tour(self, tour):
        if not tour.is_active:
            raise serializers.ValidationError("Этот тур сейчас недоступен.")
        return tour

    def validate(self, attrs):
        user = self.context["request"].user
        if Booking.objects.filter(user=user, date=attrs["date"], time=attrs["time"]).exists():
            raise serializers.ValidationError(
                "У вас уже куплен тур на эту дату и время."
            )
        return attrs
