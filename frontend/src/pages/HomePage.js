import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import Footer from '../components/Footer';

export default function HomePage() {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();

  const handleGetStarted = () => {
    if (isAuthenticated) {
      navigate('/dashboard');
    } else {
      navigate('/signup');
    }
  };
  return (
    <div className='font-sans text-gray-800'>
      <nav className='bg-white shadow-sm py-4 px-6'>
        <div className='max-w-7xl mx-auto flex justify-between items-center'>
          <h2 className='text-2xl font-bold text-blue-700'>Invoice Extractor</h2>
          <div className='flex gap-4'>
            {isAuthenticated ? (
              <button
                onClick={() => navigate('/dashboard')}
                className='px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 font-semibold transition'
              >
                Dashboard
              </button>
            ) : (
              <>
                <button
                  onClick={() => navigate('/login')}
                  className='px-4 py-2 text-gray-700 hover:text-blue-700 font-semibold transition'
                >
                  Login
                </button>
                <button
                  onClick={() => navigate('/signup')}
                  className='px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 font-semibold transition'
                >
                  Sign Up
                </button>
              </>
            )}
          </div>
        </div>
      </nav>
      <section className='relative bg-gradient-to-r from-blue-100 to-blue-50 py-32 px-6 text-center'>
        <h1 className='text-5xl md:text-6xl font-extrabold text-blue-700 mb-6'>
          Upload PDF Invoices, Auto - Sync Your Inventory
        </h1> 
        <p className='text-xl md:text-2xl mb-6 max-w-2xl mx-auto'>
          Transform PDF Invoices into Inventory Data Automatically.
          Save time,reduce errors, and streamline your workflow. 
        </p> 
        <button onClick={handleGetStarted} className='inline-block px-8 py-4 bg-blue-600 text-white font-bold rounded-lg shadow hover:bg-blue-700 transition'>
          Get Started 
        </button> 
      </section> 
      <section className='py-20 px-6 bg-white'>
        <h2 className='text-4xl font-bold text-center mb-12'>
          Why Choose Us ?
        </h2> 
        <div className='grid md:grid-cols-3 gap-8 max-w-6xl mx-auto text-center'>
          <div className='p-6 border rounded-lg shadow hover:shadow-lg transition'>
            <div className='mx-auto mb-4 w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center'>
              <svg className='w-8 h-8 text-blue-600'fill='none' stroke='currentColor' viewBox='0 0 24 24'>
                <path strokeLinecap='round' strokeLinejoin='round' strokeWidth={2} d='M13 10V3L4 14h7v7l9-11h-7z' />
              </svg> 
            </div> 
            <h3 className='text-2xl font-semibold mb-2'> Lightning Fast </h3> 
            <p> Process hundreds of invoices in minutes with 99.9 % accuracy, backed by enterprise - grade infrastructure. </p> 
          </div> 
          <div className='p-6 border rounded-lg shadow hover:shadow-lg transition'>
            <div className='mx-auto mb-4 w-16 h-16 bg-green-100 rounded-full flex items-center justify-center'>
              <svg className='w-8 h-8 text-green-600' fill='none' stroke='currentColor' viewBox='0 0 24 24'>
                <path strokeLinecap='round' strokeLinejoin='round' strokeWidth={2} d='M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z'/>
              </svg> 
            </div> 
            <h3 className='text-2xl font-semibold mb-2'> Clean, Ready - to - Use Data </h3> 
            <p> Get perfectly formatted JSON data that integrates seamlessly with any inventory management system.  </p> 
          </div> 
          <div className='p-6 border rounded-lg shadow hover:shadow-lg transition'>
            <div className='mx-auto mb-4 w-16 h-16 bg-purple-100 rounded-full flex items-center justify-center'>
              <svg className='w-8 h-8 text-purple-600' fill='none' stroke='currentColor' viewBox='0 0 24 24'>
                <path strokeLinecap='round' strokeLinejoin='round' strokeWidth={2} d='M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197m13.5-9a2.5 2.5 0 11-5 0 2.5 2.5 0 015 0z'/>
              </svg> 
            </div> 
            <h3 className='text-2xl font-semibold mb-2'> Zero Learning Curve </h3> 
            <p> Drag, drop, done.No technical knowledge required– your team will be up and running in minutes. </p> 
          </div> 
        </div> 
      </section> 

      <section className='py-20 px-6 bg-blue-50 text-center'>
        <h2 className='text-3xl font-bold mb-6'> Ready to Get Started ? </h2> 
        <p className='text-xl mb-8 max-w-2xl mx-auto text-gray-600'> Join thousands of businesses already using our platform to streamline their invoice processing. </p> 
        <button
          onClick={handleGetStarted}
          className='inline-block px-8 py-4 bg-blue-600 text-white font-bold rounded-lg shadow hover:bg-blue-700 transition text-lg'
        >
          Start Processing Invoices 
        </button> 
      </section> 
       <Footer />
    </div>
  );
}
