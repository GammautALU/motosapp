from rest_framework import serializers


class MotoSummarySerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    nombre = serializers.CharField(read_only=True)
    anio = serializers.IntegerField(read_only=True)
    cilindrada = serializers.IntegerField(read_only=True)
    precio = serializers.IntegerField(read_only=True)


class MotoCreateRequestSerializer(serializers.Serializer):
    nombre = serializers.CharField()
    anio = serializers.IntegerField()
    cilindrada = serializers.IntegerField()
    precio = serializers.IntegerField()


class MotoCreateResponseSerializer(serializers.Serializer):
    mensaje = serializers.CharField()
    moto = MotoSummarySerializer()


class MotoUpdateRequestSerializer(serializers.Serializer):
    nombre = serializers.CharField()
    marca = serializers.CharField()
    anio = serializers.IntegerField()
    cilindrada = serializers.IntegerField()
    precio = serializers.IntegerField()
    imagen = serializers.ImageField(required=False)


class MotoUpdateResponseSerializer(serializers.Serializer):
    mensaje = serializers.CharField()
    id = serializers.IntegerField()
    nombre = serializers.CharField()
    marca = serializers.CharField()
    anio = serializers.IntegerField()
    cilindrada = serializers.IntegerField()
    precio = serializers.IntegerField()
    imagen = serializers.CharField(allow_null=True)
