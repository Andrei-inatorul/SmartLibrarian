import {useEffect, useState, useRef} from 'react';

export function Login({setMode}) {
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');

    const handleLogin = () => {
        console.log('Username:', username);
        console.log('password:', password);
    };

    return (
        <div className="w-full max-w-sm p-6 bg-[#ff000000] uppercase font-ndot2 transition-all duration-300 ease-in-out">
            <h2 className="text-2xl font-semibold mb-4 font-ndot2 text-white">
                LOGIN
            </h2>
            <div className="mb-4">
                <label htmlFor="username" className="block text-sm font-medium text-white font-ndot">
                    Username
                </label>
                <input
                    id="username"
                    type="text"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    className="w-full mt-1 p-2 rounded bg-transparent border border-white text-white"
                />

                <label htmlFor="password" className="block text-sm font-medium text-white font-ndot mt-3">
                    Password
                </label>
                <input
                    id="password"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full mt-1 p-2 rounded bg-transparent border border-white text-white"
                />

                <button
                    onClick={handleLogin}
                    className="w-full py-2 px-4 border border-white text-white rounded hover:inset-shadow-sm hover:inset-shadow-white duration-300 transition ease-in-out mt-4"
                >
                    Login
                </button>

                <div className="mt-3 text-white">
                    Don't have an account?{' '}
                    <button
                        onClick={() => setMode('register')}
                        className="text-blue-300 hover:underline transition duration-300 ease-in-out"
                    >
                        Register
                    </button>
                </div>
            </div>
        </div>
    );
}

export function Register({setMode}) {
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [confirmPassword, setConfirmPassword] = useState('');
    const [email, setEmail] = useState('');

    const handleRegister = () => {
        console.log('Username:', username);
        console.log('Password:', password);
        console.log('Confirm Password:', confirmPassword);
        console.log('Email:', email);
    };

    return (
        <div className="w-full max-w-sm p-6 text-white font-ndot2 uppercase transition-all duration-300 ease-in-out">
            <h2 className="text-2xl font-semibold mb-4">Register</h2>
            <div className="mb-4">
                <label htmlFor="reg-username" className="block text-sm font-medium">
                    Username
                </label>
                <input
                    id="reg-username"
                    type="text"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    className="w-full mt-1 p-2 rounded border border-gray-300"
                />

                <label htmlFor="reg-password" className="block text-sm font-medium mt-3">
                    Password
                </label>
                <input
                    id="reg-password"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full mt-1 p-2 rounded border border-gray-300"
                />

                <label htmlFor="confirmPassword" className="block text-sm font-medium mt-3">
                    Confirm Password
                </label>
                <input
                    type="password"
                    id="confirmPassword"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    className="w-full mt-1 p-2 rounded border border-gray-300"
                />

                <label htmlFor="email" className="block text-sm font-medium mt-3">
                    Email
                </label>
                <input
                    id="email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full mt-1 p-2 rounded border border-gray-300"
                />

                <button
                    onClick={handleRegister}
                    className="w-full py-2 px-4 border border-white text-white rounded hover:bg-blue-600 mt-4"
                >
                    Register
                </button>

                <div className="mt-3">
                    Already have an account?{' '}
                    <button
                        onClick={() => setMode('login')}
                        className="text-blue-500 hover:underline transition duration-300 ease-in-out"
                    >
                        Login
                    </button>
                </div>
            </div>
        </div>
    );
}

export function LoginCard() {
    const [mode, setMode] = useState('login');
    const [coords, setCoords] = useState({x: 0, y: 0});
    const cardRef = useRef(null);

    const [isVisible, setIsVisible] = useState(true);
    const timeoutRef = useRef(null);

    useEffect(() => {
        const handleMouseMove = (event) => {
            const card = cardRef.current;
            if (!card) return;
            const rect = card.getBoundingClientRect();

            const localX = event.clientX - rect.left;
            const localY = event.clientY - rect.top;

            const x = Math.max(0, Math.min(localX, rect.width));
            const y = Math.max(0, Math.min(localY, rect.height));

            setCoords({ x, y });
        };

        window.addEventListener('mousemove', handleMouseMove);
        return () => window.removeEventListener('mousemove', handleMouseMove);
    }, []);

    const handleSetMode = (newMode) => {
        setIsVisible(false);
        timeoutRef.current = setTimeout(() => {
            setMode(newMode);
            setIsVisible(true);
            timeoutRef.current = null;
        }, 300);
    };

    useEffect(() => {
        return () => {
            if (timeoutRef.current) clearTimeout(timeoutRef.current);
        };
    }, []);

    return (
        <>
            <div className={`relative transition-all duration-300 ease-in-out ${isVisible ? 'opacity-100 translate-x-0' : 'opacity-0 translate-x-10/12'}`}>
                <div
                    ref={cardRef}
                    className="relative p-6 border-2 border-white/30 rounded-3xl inset-shadow-sm
                                inset-shadow-white/15 overflow-hidden
                              bg-white/5 backdrop-blur-xs backdrop-saturate-110 m-20">
                    <div
                        className="absolute w-[200px] h-[200px] rounded-full z-[-5] blur-2xl opacity-45"
                        style={{
                            left: `${coords.x}px`,
                            top: `${coords.y}px`,
                            transform: 'translate(-50%, -50%)',
                            background: 'radial-gradient(circle, #FFFFFF, #FFFFFF00)',
                        }}
                    />
                        {mode === 'login' ? <Login setMode={handleSetMode} /> : <Register setMode={handleSetMode} />}
                </div>
            </div>
        </>
    );
}