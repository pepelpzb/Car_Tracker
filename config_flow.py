import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import (
    DOMAIN,
    CONF_CAR_NAME,
    CONF_CAR_MAC,
    CONF_DRIVERS,
    CONF_DRIVER_TRACKER,
    CONF_DRIVER_BT,
    CONF_DRIVER_AA,
)


class CarTrackerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self.car_data = {}
        self.drivers = []

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            self.car_data = user_input
            return await self.async_step_driver()

        schema = vol.Schema({
            vol.Required(CONF_CAR_NAME): str,
            vol.Required(CONF_CAR_MAC): str,
        })
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_driver(self, user_input=None):
        if user_input is not None:
            add_another = user_input.pop("add_another", False)
            self.drivers.append(user_input)

            if add_another:
                return await self.async_step_driver()

            data = {
                **self.car_data,
                CONF_DRIVERS: self.drivers,
            }
            return self.async_create_entry(
                title=self.car_data[CONF_CAR_NAME],
                data=data,
            )

        schema = vol.Schema({
            vol.Required(CONF_DRIVER_TRACKER): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="device_tracker")
            ),
            vol.Required(CONF_DRIVER_BT): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor")
            ),
            vol.Optional(CONF_DRIVER_AA): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="binary_sensor")
            ),
            vol.Optional("add_another", default=False): bool,
        })
        return self.async_show_form(step_id="driver", data_schema=schema)
