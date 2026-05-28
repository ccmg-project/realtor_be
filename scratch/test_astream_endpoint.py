import asyncio
import httpx
import sys

async def run_live_stream_test():
    url = "http://127.0.0.1:8000"
    
    # 1. Login to get access token
    print("Logging in as broker...")
    async with httpx.AsyncClient() as client:
        try:
            login_resp = await client.post(
                f"{url}/api/v1/auth/login",
                json={"email": "broker@realtor.ai", "password": "sample-password"}
            )
            login_resp.raise_for_status()
            login_data = login_resp.json()
            token = login_data["data"]["tokens"]["access_token"]
            print(f"Logged in successfully. Token snippet: {token[:20]}...")
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"Login failed: {e}")
            print("Make sure the backend server is running on http://127.0.0.1:8000")
            return

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        # 2. Get or create a session
        print("\nFetching chat sessions...")
        sessions_resp = await client.get(f"{url}/api/v1/chat/sessions", headers=headers)
        sessions_resp.raise_for_status()
        sessions = sessions_resp.json()["data"]["items"]
        
        if sessions:
            session_id = sessions[0]["id"]
            print(f"Using existing session ID: {session_id}")
        else:
            print("No sessions found. Creating a new one...")
            create_resp = await client.post(
                f"{url}/api/v1/chat/sessions",
                json={"title": "Live Stream Test Session"},
                headers=headers
            )
            create_resp.raise_for_status()
            session_id = create_resp.json()["data"]["id"]
            print(f"Created session ID: {session_id}")

        # 3. Stream chat orchestration
        print(f"\n--- Sending message with stream=True ---")
        message_payload = {
            "session_id": session_id,
            "content": "Chào bạn, tôi muốn giới thiệu về dịch vụ AI của chúng ta",
            "stream": True
        }

        try:
            async with client.stream(
                "POST", 
                f"{url}/api/v1/chat/messages/ai", 
                json=message_payload, 
                headers=headers,
                timeout=60.0
            ) as response:
                if response.status_code != 200:
                    print(f"Error status code: {response.status_code}")
                    print(await response.aread())
                    return
                
                print("Connected to stream. Parsing events:")
                async for line in response.aiter_lines():
                    if line.strip():
                        print(line)
        except Exception as e:
            print(f"\nStream connection error: {e}")

if __name__ == "__main__":
    # Ensure stdout handles UTF-8 correctly
    if sys.platform.startswith('win'):
        import sys
        sys.stdout.reconfigure(encoding='utf-8')
    asyncio.run(run_live_stream_test())
