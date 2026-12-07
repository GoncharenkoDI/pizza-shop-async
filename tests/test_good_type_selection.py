import json

import pytest

from bot.dispatcher import Dispatcher
from bot.domain.goods import get_goods_type_label, get_goods_types
from bot.domain.shop_menu import States, build_order_info
from bot.handlers.goods_type_selection import GoodTypeSelection
from tests.mock import Mock
from tests.updates import get_chat_id_from_update, get_telegram_id_from_update, updates


@pytest.mark.asyncio
async def test_good_type_selection_execution():

    current_chat_id = 0
    current_telegram_id = 0
    current_callback_query_id = ""
    current_message_id = 0
    current_good_type = ""

    update_user_state_called = 0
    update_user_order_json_called = 0
    answer_callback_query_called = 0
    delete_message_called = 0

    send_message_text = ""

    current_state = States.WAIT_FOR_GOOD_TYPE
    current_order_data = []

    test_updates = []

    for update in updates:
        if "callback_query" not in update:
            continue
        if "data" not in update["callback_query"]:
            continue
        data = update["callback_query"]["data"]
        if data == "cancel":
            continue
        if data == "cancel_order":
            continue
        if data not in get_goods_types():
            continue
        test_updates.append(update)

    assert len(test_updates) > 0  # Verifies that there is data for testing

    async def get_user(telegram_id: int) -> dict | None:
        """
        Get complete user object from table users by telegram_id
        {id, telegram_id, created_at, state, order_json}
        """
        nonlocal current_telegram_id, current_state, current_order_data
        assert telegram_id == current_telegram_id
        return {
            "id": 1,
            "telegram_id": current_telegram_id,
            "state": current_state,
            "order_json": json.dumps(current_order_data),
        }

    async def update_user_state(telegram_id: int, state: str) -> None:
        """Update user state in table users"""
        nonlocal current_telegram_id, update_user_state_called
        assert telegram_id == current_telegram_id
        assert state == States.WAIT_FOR_GOOD_NAME
        update_user_state_called += 1

    async def update_user_order_json(telegram_id: int, order_data: list[dict]) -> None:
        """Update user state in table users"""
        nonlocal current_telegram_id, update_user_order_json_called
        assert telegram_id == current_telegram_id
        update_user_order_json_called += 1

    async def answer_callback_query(callback_query_id: str) -> bool:
        nonlocal current_callback_query_id, answer_callback_query_called
        assert current_callback_query_id == callback_query_id
        answer_callback_query_called += 1
        return True

    async def delete_message(chat_id: int, message_id: int) -> bool:
        nonlocal current_chat_id, current_message_id, delete_message_called
        assert chat_id == current_chat_id
        assert message_id == current_message_id
        delete_message_called += 1
        return True

    async def send_message(chat_id: int, text: str, **kwargs) -> dict:
        nonlocal current_chat_id, send_message_text, send_message_text
        assert chat_id == current_chat_id
        assert text == send_message_text
        return {}

    mock_storage = Mock(
        {
            "update_user_state": update_user_state,
            "update_user_order_json": update_user_order_json,
            "get_user": get_user,
        }
    )

    mock_messenger = Mock(
        {
            "answer_callback_query": answer_callback_query,
            "delete_message": delete_message,
            "send_message": send_message,
        }
    )

    dispatcher = Dispatcher(mock_storage, mock_messenger)
    dispatcher.add_handlers(GoodTypeSelection())

    for update in test_updates:
        current_telegram_id = get_telegram_id_from_update(update)
        current_chat_id = get_chat_id_from_update(update)
        current_callback_query_id = update["callback_query"]["id"]
        current_message_id = update["callback_query"]["message"]["message_id"]
        current_good_type = update["callback_query"]["data"]
        current_order_data = []
        send_message_text = build_order_info(
            [{"goods_type": get_goods_type_label(current_good_type)}]
        )

        print(f"send_message_text = {send_message_text}")
        await dispatcher.dispatch(update)

    assert update_user_state_called == len(test_updates)
    assert update_user_order_json_called == len(test_updates)
    assert answer_callback_query_called == len(test_updates)
    assert delete_message_called == len(test_updates)
