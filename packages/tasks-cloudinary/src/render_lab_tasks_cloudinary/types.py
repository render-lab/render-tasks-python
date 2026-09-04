"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

from render_lab_media_contract import MediaSource

type CloudinaryResourceType = Literal["image"] | Literal["video"] | Literal["raw"]

type CloudinaryDeliveryType = Literal["upload"] | Literal["private"] | Literal["authenticated"]


class CloudinaryAssetDTO(TypedDict):
    assetId: str
    publicId: str
    version: float
    resourceType: CloudinaryResourceType
    deliveryType: CloudinaryDeliveryType
    format: str | None
    contentType: str | None
    byteCount: float
    width: float | None
    height: float | None
    secureUrl: str
    tags: list[str]
    context: dict[str, str]
    createdAt: str


class CloudinaryAssetRef(TypedDict):
    publicId: str
    resourceType: NotRequired[CloudinaryResourceType]
    deliveryType: NotRequired[CloudinaryDeliveryType]


class TransformationDTO(TypedDict):
    transformation: str
    secureUrl: str | None


class UploadAssetInput(CloudinaryAssetRef):
    source: MediaSource
    maxSourceBytes: NotRequired[float]
    folder: NotRequired[str]
    tags: NotRequired[list[str]]
    context: NotRequired[dict[str, str]]


class UploadLargeAssetInput(UploadAssetInput):
    chunkSizeBytes: NotRequired[float]


class ReplaceAssetInput(UploadAssetInput):
    invalidate: NotRequired[bool]


class GetAssetInput(CloudinaryAssetRef):
    pass


class SearchAssetsInput(TypedDict):
    expression: str
    maxResults: NotRequired[float]
    nextCursor: NotRequired[str]


class SearchAssetsResult(TypedDict):
    assets: list[CloudinaryAssetDTO]
    nextCursor: str | None
    totalCount: float


class UpdateAssetInput(CloudinaryAssetRef):
    tags: NotRequired[list[str]]
    context: NotRequired[dict[str, str]]
    moderationStatus: NotRequired[str]


class RenameAssetInput(CloudinaryAssetRef):
    toPublicId: str
    invalidate: NotRequired[bool]


class DeleteAssetInput(CloudinaryAssetRef):
    invalidate: NotRequired[bool]


class RestoreAssetsInput(TypedDict):
    assetIds: list[str]


class GenerateDerivativesInput(CloudinaryAssetRef):
    transformations: list[str]
    notificationUrl: str


class GenerateDerivativesResult(TypedDict):
    publicId: str
    accepted: Literal[True]
    transformations: list[TransformationDTO]


class AddTagsInput(TypedDict):
    publicIds: list[str]
    tags: list[str]


class RemoveTagsInput(TypedDict):
    publicIds: list[str]
    tags: list[str]


class AssetResult(TypedDict):
    asset: CloudinaryAssetDTO


class DeleteAssetResult(TypedDict):
    publicId: str
    deleted: Literal[True]


class RestoreAssetsResult(TypedDict):
    assets: list[CloudinaryAssetDTO]


class TagAssetsResult(TypedDict):
    publicIds: list[str]
    tags: list[str]


class RenameAssetResult(TypedDict):
    asset: CloudinaryAssetDTO
