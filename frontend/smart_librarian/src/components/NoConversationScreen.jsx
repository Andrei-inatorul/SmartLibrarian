export function NoConversationScreen () {
    return(
        <div className="flex justify-center text-white text-center items-center font font-ndot2 w-full min-h-full">

            <div className={"text-2xl bg-[#141414] rounded-xl rounded-br-none p-3 text-left"}>
                <h1>
                    No active conversation! Select or add a conversation.
                </h1>

                <pre className="font-ndot2 text-lg mt-2 leading-tight animate-pulse">
                    {/*<span className={"animate-pulse"}> &gt; </span>*/}
                        {`>ㅤ                          /ᐠ - ˕ -マᶻ 𝗓 𐰁                                      ฅ/ᐠ. ̫ .ᐟ\\ฅ`}
                </pre>
            </div>

        </div>
    );
}