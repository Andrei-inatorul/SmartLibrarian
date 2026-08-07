import {useState} from "react";


export function BurgerButton({visible, setVisible}){
    return (
        <button
            onClick={() => {setVisible(!visible)}}
            className={`text-center w-full hover:cursor-pointer text-xl p-1`}
        >
            {visible?"= MENU":"- MENU"}
        </button>
    )
}

export function BurgerMenu({children, compactContent}) {
    const [visible, setVisible] = useState(false);

    return (
        <div className={`${visible ? 'w-[25%]' : 'w-[7%]'} transition-all ease-in-out text-white font-ndot2 flex flex-col`}>
            <BurgerButton visible={visible} setVisible={setVisible}/>
            <div
                className={`bg-[#141414] h-full 
                            text-white font-ndot2 flex flex-col items-center justify-center`
                }
            >
                {visible?children:compactContent}
            </div>
        </div>
    )
}