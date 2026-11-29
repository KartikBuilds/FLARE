// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// SAFE: pause() has a matching unpause(), so the paused state can be left.
contract Pausable {
    bool public paused;
    address public owner;
    mapping(address => uint256) public balances;
    constructor() { owner = msg.sender; }
    function deposit() external payable { require(!paused); balances[msg.sender] += msg.value; }
    function withdraw() external {
        require(!paused);
        uint256 a = balances[msg.sender];
        balances[msg.sender] = 0;
        (bool ok, ) = msg.sender.call{value: a}("");
        require(ok);
    }
    function pause() external { require(msg.sender == owner); paused = true; }
    function unpause() external { require(msg.sender == owner); paused = false; }
}
