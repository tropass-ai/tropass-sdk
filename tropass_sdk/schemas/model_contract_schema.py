import typing

import pydantic
from pydantic import BaseModel

from tropass_sdk import schemas as tropass_sdk_schemas
from tropass_sdk.schemas.common import DescriptionTypeEnum


class ModelSeriesDataSchema(BaseModel):
    legend_name: str
    plot_values: list[float] = pydantic.Field(default_factory=list)


class ModelPlotDataSchema(BaseModel):
    x_axis_values: list[typing.Any] = pydantic.Field(default_factory=list)
    series_data: list[ModelSeriesDataSchema] = pydantic.Field(default_factory=list)
    x_axis_split_value: str | None = None


class ModelMediaItemSchema(BaseModel):
    file_name: str
    local_abs_path: str


class ModelPrimaryDataSchema(BaseModel):
    plot_data: ModelPlotDataSchema
    media: list[ModelMediaItemSchema] = pydantic.Field(default_factory=list)


class ModelDescriptionSchema(BaseModel):
    content: str
    description_type: DescriptionTypeEnum


class ModelPanelOutputSchema(BaseModel):
    panel_output_name: str
    panel_type: str
    primary_data: ModelPrimaryDataSchema | None = None

    descriptions: list[ModelDescriptionSchema] = pydantic.Field(default_factory=list)
    attachments: list[ModelMediaItemSchema] = pydantic.Field(default_factory=list)
    panel_show_order: int | None = None


class ModelUsageSchema(BaseModel):
    """Resources spent on a task: LLM calls and speech recognition, one item per model.

    Filling `usage` is optional for a model; clients without support skip it. No request or response text here,
    only numbers and model names.
    """

    model_config = pydantic.ConfigDict(extra="ignore")

    kind: str = pydantic.Field(description="Resource kind: `llm` or `asr`.")
    model: str = pydantic.Field(description="LLM model or speech recognition version.")
    operation: str | None = pydantic.Field(default=None, description="Task mode chosen by the user.")
    calls: int = 0
    calls_without_usage: int = pydantic.Field(default=0, description="LLM responses without a `usage` field.")
    input_tokens: int = 0
    output_tokens: int = 0
    cached_input_tokens: int = 0
    duration_ms: int = pydantic.Field(default=0, description="Time spent in model requests, ms.")
    media_duration_ms: int | None = pydantic.Field(default=None, description="Recognized audio duration, ms.")
    cache: str | None = pydantic.Field(default=None, description="Recognition cache: `hit`, `miss` or `off`.")


class MLModelResponseSchema(BaseModel):
    panel_items: list[ModelPanelOutputSchema] = pydantic.Field(default_factory=list)
    usage: list[ModelUsageSchema] = pydantic.Field(default_factory=list)

    @pydantic.model_serializer(mode="wrap")
    def _skip_empty_usage(self, handler: pydantic.SerializerFunctionWrapHandler) -> dict[str, typing.Any]:
        # Responses of models without usage accounting stay the same: an empty `usage` is not serialized.
        serialized: dict[str, typing.Any] = handler(self)
        if not self.usage:
            serialized.pop("usage", None)
        return serialized


MODEL_INPUT_TYPE: typing.TypeAlias = dict[str, list[typing.Any] | dict[str, typing.Any]]
COMMON_RESOURCES_TYPE: typing.TypeAlias = dict[str, str | dict[str, typing.Any]]


class MLModelRequestSchema(BaseModel):
    model_input: MODEL_INPUT_TYPE
    common_resources: COMMON_RESOURCES_TYPE


class MLModelRequestMetadataSchema(BaseModel):
    user_id: str | None = pydantic.Field(default=None, alias=tropass_sdk_schemas.USER_ID_HEADER)  # type: ignore[literal-required]
    locale: str = pydantic.Field(default="ru", alias=tropass_sdk_schemas.USER_LOCALE_HEADER)  # type: ignore[literal-required]
    user_api_token: str | None = pydantic.Field(default=None, alias=tropass_sdk_schemas.USER_API_TOKEN_HEADER)  # type: ignore[literal-required]
    trail_id: str | None = pydantic.Field(default=None, alias=tropass_sdk_schemas.TRAIL_ID_HEADER)  # type: ignore[literal-required]
