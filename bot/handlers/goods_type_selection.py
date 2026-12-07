import asyncio
import json

from bot.domain.goods import get_goods_type_label, get_goods_names, get_goods_types
from bot.domain.messenger import Messenger
from bot.domain.shop_menu import (
    States,
    build_inline_keyboard,
    build_order_info,
)
from bot.domain.storage import Storage
from bot.handlers.handler import Handler, HandlerStatus


class GoodTypeSelection(Handler):
    def can_handle(
        self,
        update: dict,
        state: str | None,
        order_data: list[dict],
    ) -> bool:
        if state != States.WAIT_FOR_GOOD_TYPE:
            return False
        if "callback_query" not in update:
            return False
        if "data" not in update["callback_query"]:
            return False
        data: str = update["callback_query"]["data"]
        if data == "cancel":
            return False
        if data == "cancel_order":
            return False
        return data in get_goods_types()

    async def handle(
        self,
        update: dict,
        state: str | None,
        order_data: list[dict],
        storage: Storage,
        messenger: Messenger,
    ) -> HandlerStatus:
        telegram_id: int = update["callback_query"]["from"]["id"]
        callback_query_id: str = update["callback_query"]["id"]
        chat_id = update["callback_query"]["message"]["chat"]["id"]
        message_id = update["callback_query"]["message"]["message_id"]
        goods_type: str = update["callback_query"]["data"]
        order_data.append(
            {
                "goods_type": get_goods_type_label(goods_type),
                # "goods_type_label": None,
                # "goods_name": None,
                # "goods_label": None,
                # "goods_size": None,
                # "goods_size_label": None,
                # "goods_price": None,
            }
        )
        await storage.update_user_state(telegram_id, States.WAIT_FOR_GOOD_NAME)
        await storage.update_user_order_json(telegram_id, order_data)
        await messenger.answer_callback_query(callback_query_id)
        await asyncio.gather(
            messenger.delete_message(
                chat_id=chat_id,
                message_id=message_id,
            ),
            messenger.send_message(
                chat_id=chat_id,
                text=build_order_info(order_data),
                reply_markup=json.dumps(
                    {
                        "inline_keyboard": build_inline_keyboard(
                            get_goods_names(goods_type)
                        )
                    }
                ),
            ),
        )

        return HandlerStatus.STOP
