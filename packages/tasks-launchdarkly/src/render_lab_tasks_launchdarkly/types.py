"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class FlagInstructionValueVariant4RolloutItem(TypedDict):
    variationId: str
    weight: float


class FlagInstructionValueVariant6(TypedDict):
    kind: Literal["removeIncludedTarget"]
    variationId: str
    values: list[str]
    contextKind: NotRequired[str]


class FlagInstructionValueVariant5(TypedDict):
    kind: Literal["addIncludedTarget"]
    variationId: str
    values: list[str]
    contextKind: NotRequired[str]


class FlagInstructionValueVariant4(TypedDict):
    kind: Literal["updateFallthroughRollout"]
    rollout: list[FlagInstructionValueVariant4RolloutItem]


class FlagInstructionValueVariant3(TypedDict):
    kind: Literal["updateFallthroughVariation"]
    variationId: str


class FlagInstructionValueVariant2(TypedDict):
    kind: Literal["turnFlagOff"]


class FlagInstructionValueVariant1(TypedDict):
    kind: Literal["turnFlagOn"]


class SetFlagRolloutInputRolloutItem(TypedDict):
    variationId: str
    weight: float


class CreateFlagInputVariationsItem(TypedDict):
    value: VariationValue
    name: NotRequired[str]
    description: NotRequired[str]


type VariationValue = str | float | bool | None


class FlagVariation(TypedDict):
    id: str
    value: VariationValue
    name: str | None
    description: str | None


class FlagEnvironment(TypedDict):
    on: bool
    version: float


class FeatureFlagDTO(TypedDict):
    key: str
    name: str
    description: str
    kind: Literal["boolean"] | Literal["multivariate"]
    temporary: bool
    archived: bool
    variations: list[FlagVariation]
    environments: dict[str, FlagEnvironment]


class FlagRef(TypedDict):
    projectKey: str
    flagKey: str


class FlagEnvironmentRef(FlagRef):
    environmentKey: str


class CreateFlagInput(FlagRef):
    name: str
    description: NotRequired[str]
    temporary: NotRequired[bool]
    variations: list[CreateFlagInputVariationsItem]


class GetFlagInput(FlagRef):
    pass


class SetFlagEnabledInput(FlagEnvironmentRef):
    enabled: bool


class SetFlagRolloutInput(FlagEnvironmentRef):
    rollout: list[SetFlagRolloutInputRolloutItem]


class AddFlagTargetInput(FlagEnvironmentRef):
    variationId: str
    values: list[str]
    contextKind: NotRequired[str]


class RemoveFlagTargetInput(FlagEnvironmentRef):
    variationId: str
    values: list[str]
    contextKind: NotRequired[str]


type FlagInstruction = (
    FlagInstructionValueVariant1
    | FlagInstructionValueVariant2
    | FlagInstructionValueVariant3
    | FlagInstructionValueVariant4
    | FlagInstructionValueVariant5
    | FlagInstructionValueVariant6
)

type ApprovalReviewStatus = Literal["pending"] | Literal["approved"] | Literal["declined"]

type ApprovalStatus = (
    Literal["pending"] | Literal["completed"] | Literal["failed"] | Literal["scheduled"]
)


class ApprovalRequestDTO(TypedDict):
    id: str
    projectKey: str
    flagKey: str
    environmentKey: str
    description: str
    reviewStatus: ApprovalReviewStatus
    status: ApprovalStatus
    creationDate: str | None
    executionDate: str | None


class CreateApprovalRequestInput(FlagEnvironmentRef):
    description: str
    instructions: list[FlagInstruction]
    notifyMemberIds: NotRequired[list[str]]


class GetApprovalRequestInput(TypedDict):
    approvalRequestId: str


class ReviewApprovalRequestInput(TypedDict):
    approvalRequestId: str
    kind: Literal["approve"] | Literal["decline"] | Literal["comment"]
    comment: NotRequired[str]


class AwaitApprovalInput(TypedDict):
    approvalRequestId: str


class AwaitApprovalResult(TypedDict):
    approvalRequestId: str
    reviewStatus: Literal["approved"]


class ApplyApprovalRequestInput(TypedDict):
    approvalRequestId: str


class ApplyApprovalRequestResult(TypedDict):
    approvalRequestId: str
    status: ApprovalStatus


class ScheduleFlagChangeInput(FlagEnvironmentRef):
    executionDate: str
    instructions: list[FlagInstruction]
    comment: NotRequired[str]


class ScheduledChangeDTO(TypedDict):
    id: str
    executionDate: str
    instructions: list[FlagInstruction]
