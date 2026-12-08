import re
import typing as ty

import pydantic

NTFY_SH_PRIORITIES = ty.Literal[5, 4, 3, 2, 1]


class FilterConfig(pydantic.BaseModel):
    """Configuration of filters"""

    exclude_topads: bool = True
    exclude_patterns: list[re.Pattern[str]] = pydantic.Field(default_factory=list)
    require_all_patterns: list[re.Pattern[str]] = pydantic.Field(default_factory=list)
    require_location_patterns: list[re.Pattern[str]] = pydantic.Field(default_factory=list)
    fetch_full_description: bool = False

    @pydantic.field_serializer("exclude_patterns", "require_all_patterns", "require_location_patterns")
    def serialize_patterns(
        self, patterns: list[re.Pattern[str]], _info: pydantic.FieldSerializationInfo
    ) -> list[str]:
        """Serialize compiled patterns to a list of strings

        :param patterns: List of compiled patterns
        :param _info: Serialization info object
        :return: List of patterns as strings
        """
        return [p.pattern for p in patterns]


class SearchConfig(pydantic.BaseModel):
    """Configuration of a search"""

    name: str
    url: str
    recursive: bool = True
    filter: FilterConfig | None = None

    def get_effective_filter(self, global_filter: FilterConfig) -> FilterConfig:
        """Return the filter for this search: the global filter, overridden by the fields set in the search filter

        :param global_filter: Filter configuration of the whole config file
        :return: Filter configuration to use for this search
        """
        if self.filter is None:
            return global_filter
        overrides = {field: getattr(self.filter, field) for field in self.filter.model_fields_set}
        return global_filter.model_copy(update=overrides)


class NtfyShConfig(pydantic.BaseModel):
    topic: str
    priority: NTFY_SH_PRIORITIES = 3


class PushoverConfig(pydantic.BaseModel):
    token: str
    user: str
    device: list[str] = pydantic.Field(default_factory=list)

    def model_dump_api(self) -> dict[str, ty.Any]:
        data = self.model_dump()
        if self.device:
            data["device"] = ",".join(self.device)
        return data


class TelegramConfig(pydantic.BaseModel):
    bot_token: str
    chat_id: str
    link_preview: bool = False


class NotificationsConfig(pydantic.BaseModel):
    """Configuration for notifications"""

    pushover: PushoverConfig | None = None
    ntfy_sh: NtfyShConfig | None = pydantic.Field(default=None, alias="ntfy.sh")
    telegram: TelegramConfig | None = None


class Config(pydantic.BaseModel):
    """Overall configuration object"""

    filter: FilterConfig = pydantic.Field(default_factory=FilterConfig)
    notifications: NotificationsConfig = pydantic.Field(default_factory=NotificationsConfig)
    searches: list[SearchConfig] = pydantic.Field(default_factory=list)
